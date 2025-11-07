from flask import Flask, render_template_string, request
from flask_sqlalchemy import SQLAlchemy
from decimal import Decimal, ROUND_HALF_UP
import os

app = Flask(__name__)

# -------------------------------
# CONFIGURACIÓN DE LA BASE DE DATOS
# -------------------------------
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    'DATABASE_URL',
    'mysql+pymysql://root:Baby20150531@localhost:3306/costos_db'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# -------------------------------
# MODELOS
# -------------------------------
class Unit(db.Model):
    __tablename__ = 'units'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), nullable=False)
    symbol = db.Column(db.String(10), nullable=False, unique=True)
    description = db.Column(db.String(100))

class Ingredient(db.Model):
    __tablename__ = 'ingredients'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'))
    cost_per_unit = db.Column(db.Numeric(10, 6), nullable=False)
    unit = db.relationship('Unit')

class RecipeIngredient(db.Model):
    __tablename__ = 'recipe_ingredients'
    id = db.Column(db.Integer, primary_key=True)
    ingredient_id = db.Column(db.Integer, db.ForeignKey('ingredients.id'))
    quantity = db.Column(db.Numeric(10, 3), nullable=False)
    note = db.Column(db.String(200))
    ingredient = db.relationship('Ingredient')

# -------------------------------
# FUNCIÓN DE CÁLCULO
# -------------------------------
def calcular_receta(factor):
    ingredientes = RecipeIngredient.query.all()
    resultados = []
    costo_total = Decimal('0')

    for ri in ingredientes:
        cantidad = (Decimal(ri.quantity) * factor).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        costo_unitario = Decimal(ri.ingredient.cost_per_unit).quantize(Decimal('0.000001'))
        costo = (cantidad * costo_unitario).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        costo_total += costo

        nombre_mostrado = ri.ingredient.name
        if ri.note:
            nombre_mostrado += f" ({ri.note})"

        resultados.append({
            "nombre": nombre_mostrado,
            "cantidad": cantidad,
            "unidad": ri.ingredient.unit.symbol,
            "costo": costo
        })

    costo_total = costo_total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return resultados, costo_total

# -------------------------------
# RUTA PRINCIPAL
# -------------------------------
@app.route('/', methods=['GET', 'POST'])
def index():
    roles_base = Decimal('16')
    harina_base = Decimal('1200')  # gramos totales
    modo = None
    resultados = []
    costo_total = Decimal('0')
    factor = Decimal('1')
    num_roles = roles_base
    nueva_harina = harina_base

    if request.method == 'POST':
        modo = request.form.get('modo')

        if modo == 'roles':
            try:
                num_roles = Decimal(request.form['num_roles'])
            except:
                num_roles = roles_base
            factor = (num_roles / roles_base).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)

        elif modo == 'harina':
            try:
                nueva_harina = Decimal(request.form['harina'])
            except:
                nueva_harina = harina_base
            factor = (nueva_harina / harina_base).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)

        resultados, costo_total = calcular_receta(factor)

    return render_template_string("""
    <html>
    <head>
        <title>Cálculo de costos de producción</title>
        <style>
            body { font-family: Arial; margin: 40px; background-color: #fafafa; }
            table { border-collapse: collapse; width: 80%; margin-top: 20px; }
            th, td { border: 1px solid #ccc; padding: 8px; text-align: center; }
            th { background-color: #eee; }
            input { padding: 5px; margin: 5px; }
            button { padding: 6px 12px; }
            h1, h2 { color: #333; }
            .unit-table { margin-top: 40px; border: 1px solid #ccc; width: 40%; }
            .unit-table th { background-color: #dfe6e9; }
        </style>
    </head>
    <body>
        <h1>🧮 Calculadora de costos de producción</h1>
        <form method="POST">
            <h2>1️⃣ Calcular según número de roles</h2>
            <input type="hidden" name="modo" value="roles">
            <label>¿Cuántos roles quieres producir?</label>
            <input type="number" name="num_roles" value="{{ num_roles }}" step="1" min="1">
            <button type="submit">Calcular</button>
        </form>

        <form method="POST" style="margin-top:30px;">
            <h2>2️⃣ Calcular según cantidad de harina</h2>
            <input type="hidden" name="modo" value="harina">
            <label>¿Cuánta harina usarás? (g)</label>
            <input type="number" name="harina" value="{{ nueva_harina }}" step="1" min="1">
            <button type="submit">Calcular</button>
        </form>

        {% if resultados %}
        <h2>Resultados (modo: {{ modo }})</h2>
        <table>
            <tr><th>Ingrediente</th><th>Cantidad</th><th>Unidad</th><th>Costo (MXN)</th></tr>
            {% for r in resultados %}
            <tr>
                <td>{{ r.nombre }}</td>
                <td>{{ "%.2f"|format(r.cantidad) }}</td>
                <td>{{ r.unidad }}</td>
                <td>${{ "%.2f"|format(r.costo) }}</td>
            </tr>
            {% endfor %}
            <tr><th colspan="3">Costo total de producción</th><th>${{ "%.2f"|format(costo_total) }}</th></tr>
        </table>
        {% endif %}

        <h2>📏 Simbología de unidades</h2>
        <table class="unit-table">
            <tr><th>Símbolo</th><th>Significado</th></tr>
            <tr><td>g</td><td>Gramos</td></tr>
            <tr><td>ml</td><td>Mililitros</td></tr>
            <tr><td>u</td><td>Unidad (pieza, huevo, etc.)</td></tr>
        </table>
    </body>
    </html>
    """, resultados=resultados, num_roles=num_roles, nueva_harina=nueva_harina,
       costo_total=costo_total, modo=modo)

# -------------------------------
# MAIN
# -------------------------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)

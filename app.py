from flask import Flask, render_template_string, request

app = Flask(__name__)

# Удельная выработка электроэнергии (кВт*ч с одного литра топлива)
# Обоснование: k = Q * eta, где Q ~ 10.5 кВт*ч/л (теплота сгорания),
# eta ~ 0.38 (средний КПД паросилового цикла ТЭС) -> k = 10.5 * 0.38 ~ 4
K = 4.0

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Инвестиционный калькулятор: Нефтеэнерго</title>
    <style>
        body { font-family: Arial, sans-serif; background-color: #f4f6f9; margin: 30px; color: #333; }
        .container { background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0px 0px 10px rgba(0,0,0,0.1); max-width: 640px; margin: 0 auto; }
        h1 { color: #2c3e50; text-align: center; font-size: 24px; border-bottom: 2px solid #34495e; padding-bottom: 10px; }
        .form-group { margin-bottom: 15px; }
        label { display: block; font-weight: bold; margin-bottom: 5px; color: #555; }
        input { width: 95%; padding: 8px; border: 1px solid #ccc; border-radius: 4px; font-size: 16px; }
        button { width: 100%; padding: 12px; background-color: #27ae60; color: white; border: none; font-size: 18px; font-weight: bold; border-radius: 4px; cursor: pointer; margin-top: 15px; }
        button:hover { background-color: #219653; }
        .box-result { margin-top: 25px; padding: 20px; border-radius: 6px; }
        .profit { background-color: #d4edda; border-left: 6px solid #28a745; color: #155724; }
        .loss { background-color: #f8d7da; border-left: 6px solid #dc3545; color: #721c24; }
        .formula-box { margin-top: 20px; padding: 15px; background-color: #eef2f7; border-radius: 6px; font-size: 14px; color: #444; }
        .formula-box code { display: block; margin: 4px 0; }
        .breakeven { margin-top: 15px; padding: 12px; background-color: #fff8e1; border-left: 6px solid #f0ad4e; border-radius: 6px; font-size: 15px; }
    </style>
</head>
<body>

<div class="container">
    <h1> Мониторинг затрат и энергии ТЭС (Инвест-Платформа)</h1>
    <p style="text-align:center; font-style:italic; color:#7f8c8d;">Расчёт энергетической и экономической эффективности сжигания жидкого топлива</p>

    <form method="POST">
        <div class="form-group">
            <label>Объём нефтепродуктов для сжигания, V (литры):</label>
            <input type="number" step="any" name="litry" value="{{ litry }}" min="0.01" required>
        </div>

        <div class="form-group">
            <label>Стоимость 1 литра сырья, Цл (тенге):</label>
            <input type="number" step="any" name="cena_litra" value="{{ cena_litra }}" min="0.01" required>
        </div>

        <div class="form-group">
            <label>Тариф продажи электроэнергии, Т (тенге за кВт·ч):</label>
            <input type="number" step="any" name="tarif" value="{{ tarif }}" min="0.01" required>
        </div>

        <button type="submit">Рассчитать экономический эффект</button>
    </form>

    {% if calculated %}
        <div class="box-result {% if pribyl >= 0 %}profit{% else %}loss{% endif %}">
            <h3> Финансовый и энергетический отчёт:</h3>
            <p>Выработано электричества, E: <b>{{ energia }} кВт·ч</b></p>
            <p>Затраты на покупку сырья, З: <b>{{ zatraty }} тенге</b></p>
            <p>Доход от продажи энергии, Д: <b>{{ dohod }} тенге</b></p>
            <hr style="border: 0; border-top: 1px solid #ccc;">
            <p style="font-size: 18px;"><b>Чистая прибыль, П: {{ pribyl }} тенге</b></p>
            <p><i>Статус проекта: {{ status }}</i></p>
        </div>

        <div class="breakeven">
             Точка безубыточности: при текущей цене топлива минимальный тариф,
            делающий проект прибыльным, составляет
            <b>Тmin = Цл / k = {{ cena_litra }} / {{ k }} ≈ {{ tarif_min }} тенге/кВт·ч</b>.
            {% if tarif > tarif_min %}
                Ваш тариф ({{ tarif }}) выше Тmin — запас прочности проекта положительный.
            {% else %}
                Ваш тариф ({{ tarif }}) не превышает Тmin — проект на грани убыточности.
            {% endif %}
        </div>
    {% endif %}

    <div class="formula-box">
        <b>Используемая модель:</b>
        <code>E = V × k</code>
        <code>З = V × Цл</code>
        <code>Д = E × Т</code>
        <code>П = Д − З</code>
        <code>k = Q × η ≈ 10,5 × 0,38 ≈ {{ k }} кВт·ч/л</code>
        где Q — теплота сгорания топлива, η — КПД паросилового цикла ТЭС.
    </div>
</div>

</body>
</html>
"""


def calculate(litry: float, cena_litra: float, tarif: float):
    """Считает энергию, затраты, доход и прибыль по модели из проекта."""
    energia = round(litry * K, 2)
    zatraty = round(litry * cena_litra, 2)
    dohod = round(energia * tarif, 2)
    pribyl = round(dohod - zatraty, 2)
    return energia, zatraty, dohod, pribyl


def status_text(pribyl: float) -> str:
    if pribyl > 0:
        return "Проект экономически выгоден! Рекомендуется к инвестированию."
    elif pribyl == 0:
        return "Проект работает в ноль. Окупаемость сомнительна."
    else:
        return "Внимание! Проект убыточен. Затраты превышают доходы."


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        litry = float(request.form.get('litry', 0) or 0)
        cena_litra = float(request.form.get('cena_litra', 0) or 0)
        tarif = float(request.form.get('tarif', 0) or 0)

        energia, zatraty, dohod, pribyl = calculate(litry, cena_litra, tarif)
        status = status_text(pribyl)
        tarif_min = round(cena_litra / K, 2) if K else 0

        return render_template_string(
            HTML_TEMPLATE,
            calculated=True,
            litry=litry, cena_litra=cena_litra, tarif=tarif,
            energia=energia, zatraty=zatraty, dohod=dohod,
            pribyl=pribyl, status=status,
            k=K, tarif_min=tarif_min,
        )

    # Значения по умолчанию — базовый сценарий из раздела 6.3 документа
    return render_template_string(
        HTML_TEMPLATE,
        calculated=False,
        litry=1000, cena_litra=150, tarif=45,
        k=K, tarif_min=round(150 / K, 2),
    )


if __name__ == '__main__':
    app.run(debug=True, port=5001)
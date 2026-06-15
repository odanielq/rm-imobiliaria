from __future__ import annotations

from pathlib import Path

from flask import Flask, render_template, request, send_file, session

from .config import Config
from .services import OrcamentoErro, calcular_orcamento, gerar_csv_12_parcelas


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    @app.get("/")
    def index():
        return render_template("index.html", resultado=None, erro=None)

    @app.post("/orcamento")
    def orcamento():
        try:
            resultado = calcular_orcamento(request.form.to_dict())
            session["ultimo_form"] = request.form.to_dict()
            return render_template("index.html", resultado=resultado, erro=None)
        except OrcamentoErro as erro:
            return render_template("index.html", resultado=None, erro=str(erro)), 400
        except Exception:
            return render_template("index.html", resultado=None, erro="Erro inesperado ao gerar orçamento."), 500

    @app.get("/csv")
    def baixar_csv():
        try:
            form = session.get("ultimo_form")
            if not form:
                raise OrcamentoErro("Gere um orçamento antes de baixar o CSV.")
            resultado = calcular_orcamento(form)
            caminho = gerar_csv_12_parcelas(resultado, Path(app.instance_path) / "csv")
            return send_file(caminho, as_attachment=True, download_name=caminho.name)
        except OrcamentoErro as erro:
            return render_template("index.html", resultado=None, erro=str(erro)), 400
        except Exception:
            return render_template("index.html", resultado=None, erro="Erro inesperado ao gerar CSV."), 500

    return app

#!/usr/bin/env python3
"""Gera os prints atualizados em docs/telas/ em modo offscreen (sem abrir janela)."""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TELAS = ROOT / "docs" / "telas"

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "sisavalia_mpl"))
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from plugins._neural import NeuralConfig, train_neural  # noqa: E402
from plugins.rede_neural import NeuralDialog  # noqa: E402
from ui.main_window import MainWindow  # noqa: E402
from ui.nbr_tables import NBRTablesDialog  # noqa: E402
from ui.theme import apply_theme  # noqa: E402


def pump(app: QApplication, steps: int = 12) -> None:
    for _ in range(steps):
        app.processEvents()
        time.sleep(0.01)


def grab(widget: QWidget, filename: str, app: QApplication) -> Path:
    pump(app)
    canvas = getattr(widget, "_canvas", None)
    if canvas is not None:
        canvas.draw()
        pump(app, 4)
    target = TELAS / filename
    ok = widget.grab().save(str(target), "PNG")
    assert ok and target.stat().st_size > 1000, f"Falha ao salvar {target}"
    print(f"OK: {target.relative_to(ROOT)} ({target.stat().st_size} bytes)")
    return target


def main() -> int:
    TELAS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sisavalia_shots_") as tmp:
        os.environ["XDG_DATA_HOME"] = tmp
        app = QApplication.instance() or QApplication([])
        apply_theme(app, "Normal")

        win = MainWindow()
        win._startup_done = True
        win.resize(1360, 860)
        win.show()
        grab(win, "tela_inicial.png", app)

        win.open_example()
        pump(app, 20)
        grab(win, "aba_dados.png", app)

        win.resize(1366, 768)
        grab(win, "tela_baixa_resolucao.png", app)
        win.resize(1360, 860)

        win.workspace.setCurrentIndex(1)
        grab(win, "aba_regressao.png", app)

        grab(win.regression_tab.fit_plot, "graficos_melhorados.png", app)

        item = win.manager.add_evaluated(
            "Apartamento exemplo", {"Area_m2": 80, "Padrao": 2, "Idade_anos": 5}
        )
        win.evaluation_tab.refresh()
        win.evaluation_tab.select_evaluated_id(item["id"])
        win.workspace.setCurrentIndex(2)
        grab(win, "aba_avaliacao.png", app)

        nbr = NBRTablesDialog(win)
        nbr.resize(1040, 720)
        nbr.show()
        grab(nbr, "tabelas_nbr.png", app)
        nbr.close()

        neural = NeuralDialog(win.manager.df, win)
        neural.resize(1120, 860)
        neural.show()
        result = train_neural(
            win.manager.df, "Valor_unitario", ["Area_m2", "Padrao", "Idade_anos"],
            NeuralConfig(hidden_layers=(16, 8), max_iter=400, early_stopping=False, random_state=42),
            active=[bool(v) for v in win.manager.active],
        )
        neural._finished(result)
        grab(neural.shap_plot, "rede_neural_shap.png", app)
        neural.close()

        win.dirty = False
        win.close()
        pump(app, 5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

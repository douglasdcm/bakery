from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QInputDialog,
    QMessageBox,
)

from bakery.backend.repository import DB
from bakery.backend.scenarios import (
    scenario_close_cash,
    scenario_open_cash,
    scenario_sangria_withdraw_cash,
)


class CashPage(QWidget):
    def __init__(self):
        super().__init__()

        self.layout = QVBoxLayout(self)

        self.status = QLabel()
        self.status.setStyleSheet("font-size: 18px;")

        self.open_button = QPushButton("Abrir Caixa")
        self.open_button.clicked.connect(self.open_cash_register)

        self.withdraw_button = QPushButton("Sangria")
        self.withdraw_button.clicked.connect(self.withdraw)

        self.close_button = QPushButton("Fechar Caixa")
        self.close_button.clicked.connect(self.close_cash_register)

        self.layout.addWidget(self.status)
        self.layout.addWidget(self.open_button)
        self.layout.addWidget(self.withdraw_button)
        self.layout.addWidget(self.close_button)

        self.refresh()

    def refresh(self):
        if DB.get_open_cash_register():
            self.status.setText("Caixa aberto")
        else:
            self.status.setText("Caixa fechado")

    def open_cash_register(self):
        value, ok = QInputDialog.getDouble(
            self,
            "Abrir Caixa",
            "Valor inicial:",
            200,
            0,
            999999,
            2,
        )

        if ok:
            try:
                scenario_open_cash(value)
                self.refresh()
                QMessageBox.information(self, "Sucesso", "Caixa aberto")
            except Exception as error:
                QMessageBox.warning(self, "Erro", str(error))

    def withdraw(self):
        value, ok = QInputDialog.getDouble(
            self,
            "Sangria",
            "Valor:",
            0,
            0,
            999999,
            2,
        )

        if ok:
            scenario_sangria_withdraw_cash(value)
            QMessageBox.information(self, "Sucesso", "Sangria registrada")

    def close_cash_register(self):
        try:
            result = scenario_close_cash(role="Gerente")
            QMessageBox.information(
                self,
                "Fechamento",
                f"Total vendido: R$ {result['total_sales']:.2f}",
            )
            self.refresh()

        except Exception as error:
            QMessageBox.warning(self, "Erro", str(error))

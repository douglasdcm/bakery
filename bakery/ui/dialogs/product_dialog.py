from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QDoubleSpinBox,
    QCheckBox,
    QPushButton,
    QMessageBox,
)

from bakery.backend.scenarios import scenario_create_product


class ProductDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Novo Produto")

        layout = QVBoxLayout(self)

        self.name = QLineEdit()
        self.price = QDoubleSpinBox()
        self.price.setMaximum(10000)
        self.price.setPrefix("R$ ")

        self.minimum_stock = QDoubleSpinBox()
        self.minimum_stock.setMaximum(10000)

        self.by_weight = QCheckBox("Vendido por peso")

        save = QPushButton("Salvar")
        save.clicked.connect(self.save)
        self.save_button = save

        layout.addWidget(QLabel("Nome"))
        layout.addWidget(self.name)
        layout.addWidget(QLabel("Preço"))
        layout.addWidget(self.price)
        layout.addWidget(QLabel("Estoque mínimo"))
        layout.addWidget(self.minimum_stock)
        layout.addWidget(self.by_weight)
        layout.addWidget(save)

    def save(self):
        try:
            scenario_create_product(
                name=self.name.text(),
                category="Padaria",
                price=self.price.value(),
                minimum_stock=self.minimum_stock.value(),
                weight=self.by_weight.isChecked(),
                role="Gerente",
            )

            self.accept()

        except Exception as error:
            QMessageBox.warning(self, "Erro", str(error))

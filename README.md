# Cenários Gherkin para um Piloto de Sistema de Padaria usando Guará

## Objetivo

Criar um núcleo reutilizável para padarias que possa ser customizado para diferentes clientes.

Os módulos principais do piloto devem ser:

* Cadastro de produtos
* Controle de estoque
* Vendas no balcão
* Caixa
* Clientes
* Relatórios
* Compras e reposição
* Controle de validade
* Usuários e permissões

---

# Cadastro de Produtos

```gherkin
Feature: Cadastro de produtos

  Scenario: Cadastrar um novo produto de padaria
    Given que estou na tela de cadastro de produtos
    When informo:
      | nome           | Pão Francês |
      | categoria      | Padaria     |
      | preço          | 0.90        |
      | estoque mínimo | 100         |
    And clico em salvar
    Then o produto deve ser cadastrado com sucesso
```

```gherkin
Scenario: Impedir cadastro de produto duplicado
  Given que já existe um produto chamado "Pão Francês"
  When tento cadastrar outro produto com o mesmo nome
  Then devo ver a mensagem "Produto já cadastrado"
```

```gherkin
Scenario: Alterar preço de um produto
  Given que existe o produto "Bolo de Cenoura"
  When altero o preço para "32.00"
  Then o novo preço deve ser salvo
```

---

# Controle de Estoque

```gherkin
Feature: Controle de estoque

  Scenario: Dar entrada em estoque
    Given que existe o produto "Leite"
    And o estoque atual é 10
    When registro entrada de 20 unidades
    Then o estoque deve passar para 30
```

```gherkin
Scenario: Dar baixa no estoque após venda
  Given que existe o produto "Pão Francês"
  And o estoque atual é 200
  When realizo a venda de 15 unidades
  Then o estoque deve passar para 185
```

```gherkin
Scenario: Alertar estoque abaixo do mínimo
  Given que o produto "Café" possui estoque mínimo de 10
  And o estoque atual é 8
  When acesso o painel de estoque
  Then o produto deve aparecer como "Estoque Baixo"
```

```gherkin
Scenario: Impedir venda sem estoque suficiente
  Given que o produto "Refrigerante" possui 2 unidades em estoque
  When tento vender 3 unidades
  Then devo ver a mensagem "Estoque insuficiente"
```

---

# Controle de Validade

```gherkin
Feature: Controle de validade

  Scenario: Registrar lote com data de validade
    Given que existe o produto "Presunto"
    When registro um lote com validade em "2026-05-01"
    Then o lote deve ficar associado ao produto
```

```gherkin
Scenario: Alertar produtos próximos do vencimento
  Given que existe um lote de "Queijo" vencendo em 3 dias
  When acesso o painel de validade
  Then o lote deve aparecer na lista de vencimento próximo
```

```gherkin
Scenario: Impedir venda de produto vencido
  Given que existe um lote de "Iogurte" vencido
  When tento realizar a venda
  Then devo ver a mensagem "Produto vencido"
```

---

# Venda no Balcão

```gherkin
Feature: Venda no balcão

  Scenario: Realizar venda simples
    Given que existe o produto "Pão Francês"
    When adiciono 10 unidades ao carrinho
    And finalizo a venda
    Then a venda deve ser registrada
    And o estoque deve ser atualizado
```

```gherkin
Scenario: Aplicar desconto na venda
  Given que existe uma venda no valor de 100.00
  When aplico desconto de 10%
  Then o valor final deve ser 90.00
```

```gherkin
Scenario: Cancelar item da venda
  Given que existe uma venda com:
    | item         | quantidade |
    | Refrigerante | 2          |
    | Salgado      | 3          |
  When removo o item "Refrigerante"
  Then a venda deve permanecer apenas com "Salgado"
```

```gherkin
Scenario: Finalizar venda em dinheiro
  Given que a venda totaliza 25.00
  When o cliente paga 30.00 em dinheiro
  Then o troco deve ser 5.00
```

```gherkin
Scenario: Finalizar venda com múltiplas formas de pagamento
  Given que a venda totaliza 100.00
  When o cliente paga:
    | forma      | valor |
    | Dinheiro   | 40.00 |
    | Cartão     | 60.00 |
  Then a venda deve ser finalizada com sucesso
```

---

# Caixa

```gherkin
Feature: Caixa

  Scenario: Abrir caixa
    Given que não existe caixa aberto
    When abro o caixa com valor inicial de 200.00
    Then o caixa deve ficar disponível para vendas
```

```gherkin
Scenario: Impedir abrir dois caixas simultaneamente
  Given que já existe um caixa aberto
  When tento abrir outro caixa
  Then devo ver a mensagem "Já existe um caixa aberto"
```

```gherkin
Scenario: Registrar sangria
  Given que existe um caixa aberto
  When retiro 100.00 do caixa
  Then a movimentação deve ser registrada
```

```gherkin
Scenario: Fechar caixa
  Given que existe um caixa aberto
  And o total vendido no dia foi 1500.00
  When fecho o caixa
  Then o sistema deve gerar o resumo do dia
```

---

# Clientes

```gherkin
Feature: Clientes

  Scenario: Cadastrar cliente
    Given que estou na tela de clientes
    When cadastro:
      | nome      | João da Silva |
      | telefone  | 31999999999   |
    Then o cliente deve ser salvo
```

```gherkin
Scenario: Vincular venda a cliente
  Given que existe o cliente "João da Silva"
  When realizo uma venda para esse cliente
  Then a venda deve ficar associada ao cliente
```

```gherkin
Scenario: Consultar histórico de compras do cliente
  Given que o cliente "João da Silva" possui compras registradas
  When acesso o histórico do cliente
  Then devo visualizar todas as compras realizadas
```

---

# Compras e Reposição

```gherkin
Feature: Compras e reposição

  Scenario: Gerar sugestão automática de compra
    Given que o produto "Farinha" está abaixo do estoque mínimo
    When acesso o relatório de reposição
    Then o produto deve aparecer como sugestão de compra
```

```gherkin
Scenario: Registrar compra de fornecedor
  Given que existe o fornecedor "Distribuidora Minas"
  When registro uma compra de 50 unidades de "Farinha"
  Then o estoque deve ser atualizado
```

---

# Relatórios

```gherkin
Feature: Relatórios

  Scenario: Consultar produtos mais vendidos
    Given que existem vendas registradas no mês
    When acesso o relatório de produtos mais vendidos
    Then devo visualizar os produtos ordenados pela quantidade vendida
```

```gherkin
Scenario: Consultar faturamento diário
  Given que existem vendas realizadas hoje
  When acesso o relatório financeiro do dia
  Then devo visualizar o total vendido
```

```gherkin
Scenario: Consultar lucro por produto
  Given que os produtos possuem preço de custo e venda
  When acesso o relatório de lucro
  Then devo visualizar a margem de cada produto
```

---

# Usuários e Permissões

```gherkin
Feature: Usuários e permissões

  Scenario: Permitir apenas gerente alterar preços
    Given que existe um usuário com perfil "Atendente"
    When tento alterar o preço de um produto
    Then devo ver a mensagem "Acesso negado"
```

```gherkin
Scenario: Permitir gerente fechar caixa
  Given que existe um usuário com perfil "Gerente"
  When o gerente fecha o caixa
  Then o fechamento deve ser realizado com sucesso
```

---

# Cenários de Customização por Cliente

```gherkin
Scenario: Padaria que vende por peso
  Given que o produto "Pão de Queijo" é vendido por peso
  When informo 0.350 kg
  Then o sistema deve calcular o valor proporcional
```

```gherkin
Scenario: Padaria com entrega
  Given que existe uma venda para entrega
  When informo o endereço do cliente
  Then a venda deve ser marcada como "Entrega"
```

```gherkin
Scenario: Padaria com comanda
  Given que existe uma comanda aberta para a mesa 10
  When adiciono um item na comanda
  Then o item deve ficar pendente até o fechamento
```

```gherkin
Scenario: Padaria com produção própria
  Given que existe a receita do produto "Pão Francês"
  When produzo 100 unidades
  Then os ingredientes devem ser baixados do estoque
```

# Sugestão de Estrutura Inicial no Guará

* Transactions:

  * CreateProduct
  * UpdateProductPrice
  * AddStock
  * RegisterSale
  * OpenCashRegister
  * CloseCashRegister
  * RegisterCustomer
  * RegisterPurchase
  * GenerateReplenishmentSuggestion

* Entities:

  * Product
  * Stock
  * Sale
  * CashRegister
  * Customer
  * Supplier
  * Purchase
  * Batch

* Regras reutilizáveis:

  * ProdutoDuplicado
  * EstoqueInsuficiente
  * ProdutoVencido
  * CaixaJaAberto
  * UsuarioSemPermissao

Essa base deve permitir criar rapidamente um piloto genérico e depois customizar apenas os cenários específicos de cada padaria.

PostgreSQL database of a cafe's sales in 2023 (from 2023-01-01 to
2023-12-31). Values are stored in English: translate the user's words.

Tables:

- sales: one row per sale.
  - sale_id integer, primary key
  - item text, NOT NULL, references menu_items
  - quantity integer, NOT NULL, > 0
  - unit_price numeric(10,2), NOT NULL, the menu price of the item
  - total_amount numeric(10,2), NOT NULL, = quantity * unit_price
  - payment_method text, NULL when unknown, references payment_methods
  - location text, NULL when unknown, references locations
  - transaction_date date, NOT NULL
  - source_transaction_id text, id in the original file
- menu_items(item text primary key, unit_price numeric(10,2)): 8 items,
  Cake 3.00, Coffee 2.00, Cookie 1.00, Juice 3.00, Salad 5.00,
  Sandwich 4.00, Smoothie 4.00, Tea 1.50.
- payment_methods(payment_method text primary key): 'Cash',
  'Credit Card', 'Digital Wallet'.
- locations(location text primary key): 'In-store' (sur place),
  'Takeaway' (à emporter).
- sales_rejects: rows of the original file that could not be loaded. Same
  columns as sales, all nullable, plus reject_id integer and reject_reason
  text (in French, for example 'Non renseigné : article, date').

Views, computed on all sales:

- sales_kpis: one row, sales_count, revenue, quantity, average_basket,
  first_date, last_date.
- sales_by_month: month (date, first day of the month), sales_count,
  revenue, quantity.
- sales_by_item: item, sales_count, revenue, quantity.
- sales_by_payment_method: payment_method ('Non renseigné' when unknown),
  sales_count, revenue.
- sales_by_location: location ('Non renseigné' when unknown),
  sales_count, revenue.

Vocabulary: revenue / chiffre d'affaires = sum(total_amount); a sale /
vente = one row of sales; quantities sold = sum(quantity); average basket /
panier moyen = average total_amount of a sale. French item names: café =
Coffee, thé = Tea, gâteau = Cake, jus = Juice, salade = Salad, sandwich =
Sandwich, smoothie = Smoothie, cookie = Cookie. Paiement : espèces = Cash,
carte bancaire = Credit Card, portefeuille numérique / paiement mobile =
Digital Wallet.

Amounts have no currency in the data: do not add a currency symbol.

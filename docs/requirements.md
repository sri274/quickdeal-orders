# QuickDeal Order Manager: Requirements

## Scope
A command-line application for QuickDeal Electronics to manage customers,
products and sales orders, with stock control and reporting. It replaces
spreadsheets so order totals, discounts and stock stay in step. Data is
stored in an SQLite database.

## Users
- Clerk: takes orders, discount up to 10 percent.
- Manager: all Clerk actions, plus discount above 10 percent and
  cancelling an already Approved order.

## Functional requirements
FR1. Users log in with a username and password (3 attempts).
FR2. Add a customer with validated name and email (email must be unique).
FR3. Add a product with category, unit price and opening stock.
FR4. Place an order for a customer with one or more items; a product can
     appear only once per order.
FR5. Calculate gross, net amount and priority (High Value if net is 100,000
     or more, else Standard) for every order.
FR6. Enforce discount range 0 to 30 percent; a Clerk is limited to 10 percent.
FR7. Ship an order: reduce stock for all items, all-or-nothing, and reject
     the shipment if any item lacks stock.
FR8. Cancel an order with a mandatory reason; Shipped orders cannot be cancelled.
FR9. View an order and search customers by name.
FR10. Report total net value (excluding cancelled orders), order count and
      High Value vs Standard split.
FR11. Export the report to report.json.
FR12. Log INFO, WARN and ERROR events to app.log.

## Non-functional requirements
- Reliability: every shipment runs in one transaction (commit or roll back);
  database constraints (CHECK, UNIQUE, FOREIGN KEY) protect data integrity.
- Security: passwords stored as salted hashes; all SQL uses parameterised
  queries; role-based access control for discounts and cancellations.
- Performance: common operations respond in under 1 second for the expected
  data size; an index on orders(customer_id) speeds customer queries.
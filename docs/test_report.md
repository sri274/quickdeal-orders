# QuickDeal Order Manager: Test Report (B7)

Run command: `python -m unittest discover -s tests -v` (in-memory SQLite database seeded with Section 2 data)

| Test ID | Scenario | Input | Expected | Actual | Result |
|---|---|---|---|---|---|
| TC01 | Standard discount | Gross 134,000, 5 percent | 127300.00 | 127300.00 | Pass |
| TC02 | Bulk discount applies | 50,000 with quantity 20 | 49000.00 | 49000.00 | Pass |
| TC03 | Bulk discount does not apply | 50,000 with quantity 19 | 50000.00 | 50000.00 | Pass |
| TC04 | Invalid discount | 35 percent | InvalidDiscountError | InvalidDiscountError | Pass |
| TC05 | Reduce stock | Stock 120, reduce 10 | 110 | 110 | Pass |
| TC06 | Insufficient stock | Stock 40, reduce 50 | InsufficientStockError, stock stays 40 | InsufficientStockError, stock stays 40 | Pass |
| TC07 | Duplicate item in order | Add P002 twice | ValueError: Duplicate product P002 in order | ValueError: Duplicate product P002 in order | Pass |
| TC08 | Rollback on failed shipping | Order with P003 x 3 and P001 x 50 | P003 stays at its original stock | P003 stays at 120 | Pass |
| TC09 | Foreign key protects customer | Delete customer 1 | Delete rejected, customer still present | IntegrityError, customer 1 still present | Pass |
| TC10 | Priority label | Net 99,999.99 and 100,000.00 | Standard and High Value | Standard and High Value | Pass |
| IT01 | Integration: scenario S1 to S10 | Steps S1 to S10 in order | P001 = 40, P002 = 190, P003 = 110; 1002 Shipped, 1007 Cancelled, 1008 Submitted | Same as expected | Pass |


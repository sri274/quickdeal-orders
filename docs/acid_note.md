Atomicity: Shipping order 1008 either updates every item or none; when P001 failed, the earlier P003 change was rolled back.
Consistency: CHECK, FOREIGN KEY and UNIQUE constraints keep data valid, for example stock never goes below 0 and no order exists for a missing customer.
Isolation: A shipment in progress is not visible to other users until it commits, so nobody reads half-updated stock such as P003 = 107.
Durability: Once the shipment of order 1002 is committed, P003 = 110 stays in quickdeal.db even if the program crashes or the PC restarts.
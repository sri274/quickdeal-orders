# REST Note (B9)

## Exposing orders over a REST API

| Operation | HTTP method | Example URL | Typical success code |
|---|---|---|---|
| Create an order | POST | /orders | 201 Created |
| Read one order | GET | /orders/1001 | 200 OK |
| Update order status | PUT | /orders/1001 | 200 OK |
| Delete a draft order | DELETE | /orders/1001 | 204 No Content |

## REST with JSON compared with SOAP with XML

REST uses ordinary HTTP methods and one URL per resource (for example GET /orders/1001) and usually exchanges light JSON. SOAP wraps every call in an XML envelope, normally sent to a single endpoint, and is described by a strict WSDL contract.

JSON is shorter and easier to read and parse, so REST suits web and mobile clients. SOAP with XML is heavier, but its strict contracts and built-in standards such as WS-Security are why it is still used in banking and enterprise integrations.

For QuickDeal, REST with JSON is the better fit for exposing orders, and it matches the `report.json` that menu option 9 already produces.
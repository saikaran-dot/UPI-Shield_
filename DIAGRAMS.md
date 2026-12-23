# UPI Shield Technical Diagrams

## System architecture

```mermaid
flowchart TB
  B[Customer browser] --> W[Merchant storefront HTML / JS]
  B --> A[Awareness academy HTML / JS]
  W --> S[Flask storefront adapter]
  A --> Q[Flask awareness / quiz API]
  S --> C[Commerce services: products, orders, coupons]
  S --> P[Payment request service]
  P --> V[Independent verification engine]
  SP[Privileged sandbox simulator] --> H[Signed webhook handler]
  H --> V
  C --> DB[(MariaDB: upi_shield_db)]
  P --> DB
  V --> DB
  Q --> DB
```

## Use-case diagram

```mermaid
flowchart LR
  Customer([Customer]) --> Browse((Browse products))
  Customer --> Cart((Manage cart))
  Customer --> Checkout((Create order))
  Customer --> Verify((Check payment status))
  Customer --> Learn((Read scam guides))
  Customer --> Quiz((Take safety quiz))
  Merchant([Merchant operator]) --> Products((Manage product records))
  Merchant --> Orders((Review orders))
  Sandbox([Sandbox administrator]) --> Simulate((Simulate provider event))
  Checkout --> Verify
  Simulate --> Verify
  Quiz --> Persist((Store answers and score))
```

## DFD Level 0 (context)

```mermaid
flowchart LR
  C[Customer] -->|Browse, order, quiz answers| U((UPI Shield System))
  U -->|Products, order status, feedback| C
  M[Merchant operator] -->|Product and merchant data| U
  U -->|Order and verification status| M
  P[Sandbox provider] -->|Signed payment event| U
  U -->|Payment request context| P
  U <-->|Persist and retrieve| DB[(MariaDB)]
```

## DFD Level 1 (decomposition)

```mermaid
flowchart TB
  C[Customer] -->|Select products| P1((1. Catalogue and cart))
  P1 -->|Selected items| P2((2. Server-priced checkout))
  P2 -->|Order record| D1[(Orders / items)]
  P2 -->|Payment request| P3((3. Payment service))
  P3 --> D2[(Payment requests)]
  S[Sandbox provider] -->|HMAC-signed event| P4((4. Webhook authentication))
  P4 -->|Validated event| P5((5. Verification engine))
  P5 --> D3[(Transactions / verification history)]
  P5 -->|Paid only if VERIFIED| D1
  P5 -->|Result| C
  C -->|Quiz answers| P6((6. Awareness and quiz))
  P6 --> D4[(Quiz questions / attempts)]
  P6 -->|Feedback and score| C
```

## ER diagram

See [ER_DIAGRAM.md](../ER_DIAGRAM.md). The `quiz_attempts` table has a foreign key to `users` and to `quiz_questions`; the API creates a synthetic anonymous user for each browser session quiz identity.

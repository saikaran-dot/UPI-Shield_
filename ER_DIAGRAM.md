# UPI Shield Entity-Relationship Diagram

```mermaid
erDiagram
  users ||--o{ merchants : owns
  users ||--o{ orders : places
  users ||--o{ quiz_attempts : takes
  users ||--o{ audit_logs : acts
  merchants ||--o{ products : lists
  merchants ||--o{ coupons : issues
  merchants ||--o{ orders : receives
  merchants ||--o{ payment_requests : accepts
  merchants ||--o{ payment_transactions : records
  merchants ||--o{ audit_logs : relates
  orders ||--|{ order_items : contains
  products ||--o{ order_items : purchased_as
  orders ||--o{ payment_requests : initiates
  payment_requests ||--o{ payment_transactions : confirms
  payment_requests ||--o{ verification_results : evaluated_by
  quiz_questions ||--o{ quiz_attempts : answered_in
  users { int id PK
    string email UK
    string role
  }
  merchants { int id PK
    int owner_user_id FK
    string upi_id UK
  }
  products { int id PK
    int merchant_id FK
    bigint price_paise
    decimal price "computed INR"
  }
  orders { int id PK
    int merchant_id FK
    int user_id FK
    bigint amount_paise
    decimal amount "computed INR"
    string status
  }
  order_items { int id PK
    int order_id FK
    int product_id FK
    int quantity
    decimal unit_price "computed INR"
  }
  payment_requests { int id PK
    int order_id FK
    int merchant_id FK
    string idempotency_key UK
    string transaction_id UK
    decimal amount "computed INR"
  }
  payment_transactions { int id PK
    int payment_request_id FK
    int merchant_id FK
    string transaction_id UK
    decimal amount "computed INR"
  }
  verification_results { int id PK
    int payment_request_id FK
    string status
  }
  coupons { int id PK
    int merchant_id FK
    string code
  }
  audit_logs { bigint id PK
    int actor_user_id FK
    int merchant_id FK
  }
  quiz_questions { int id PK
    string correct_option
  }
  quiz_attempts { int id PK
    int user_id FK
    int question_id FK
  }
  webhook_events { int id PK
    string event_id UK
  }
```

`webhook_events` is an additional table required by the existing payment engine for replay protection. `UK` denotes a unique key. The merchant coupon code is unique per merchant.

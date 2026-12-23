-- UPI Shield MariaDB 10.5+ schema. Generated from SQLAlchemy metadata.
-- Fresh database only. Do not run against existing populated schemas.
CREATE DATABASE IF NOT EXISTS upi_shield_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE upi_shield_db;

CREATE TABLE quiz_questions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	question VARCHAR(500) NOT NULL, 
	option_a VARCHAR(255) NOT NULL, 
	option_b VARCHAR(255) NOT NULL, 
	option_c VARCHAR(255) NOT NULL, 
	option_d VARCHAR(255) NOT NULL, 
	correct_option VARCHAR(1) NOT NULL, 
	explanation VARCHAR(1000) NOT NULL, 
	active BOOL NOT NULL DEFAULT 1, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_correct_option CHECK (correct_option IN ('A','B','C','D'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	email VARCHAR(254) NOT NULL, 
	display_name VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(255), 
	`role` VARCHAR(20) NOT NULL DEFAULT 'CUSTOMER', 
	status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE', 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	UNIQUE (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE webhook_events (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	event_id VARCHAR(128) NOT NULL, 
	received_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	UNIQUE (event_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE merchants (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(120) NOT NULL, 
	upi_id VARCHAR(255) NOT NULL, 
	owner_user_id INTEGER, 
	status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE', 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	UNIQUE (upi_id), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_merchants_owner_status ON merchants (owner_user_id, status);

CREATE TABLE quiz_attempts (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	question_id INTEGER NOT NULL, 
	selected_option VARCHAR(1) NOT NULL, 
	is_correct BOOL NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(question_id) REFERENCES quiz_questions (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_quiz_attempts_user_created ON quiz_attempts (user_id, created_at);

CREATE TABLE audit_logs (
	id BIGINT NOT NULL AUTO_INCREMENT, 
	actor_user_id INTEGER, 
	merchant_id INTEGER, 
	action VARCHAR(80) NOT NULL, 
	entity_type VARCHAR(50) NOT NULL, 
	entity_id VARCHAR(80) NOT NULL, 
	details JSON, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (id), 
	FOREIGN KEY(merchant_id) REFERENCES merchants (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_audit_entity ON audit_logs (entity_type, entity_id);

CREATE INDEX ix_audit_created ON audit_logs (created_at);

CREATE TABLE coupons (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	merchant_id INTEGER NOT NULL, 
	code VARCHAR(40) NOT NULL, 
	percent_off INTEGER NOT NULL, 
	expires_at DATETIME, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_merchant_coupon UNIQUE (merchant_id, code), 
	CONSTRAINT ck_coupon_percent CHECK (percent_off BETWEEN 0 AND 99), 
	FOREIGN KEY(merchant_id) REFERENCES merchants (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_coupons_expiry ON coupons (expires_at);

CREATE TABLE orders (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	merchant_id INTEGER NOT NULL, 
	user_id INTEGER, 
	amount_paise BIGINT NOT NULL, 
	amount DECIMAL(12,2) GENERATED ALWAYS AS (amount_paise / 100.0) STORED, 
	discount_paise BIGINT NOT NULL DEFAULT 0, 
	discount DECIMAL(12,2) GENERATED ALWAYS AS (discount_paise / 100.0) STORED, 
	status VARCHAR(20) NOT NULL DEFAULT 'CREATED', 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_order_amount CHECK (amount_paise > 0 AND amount_paise <= 999999999999), 
	CONSTRAINT ck_order_discount CHECK (discount_paise >= 0), 
	FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_orders_user_created ON orders (user_id, created_at);

CREATE INDEX ix_orders_merchant_status ON orders (merchant_id, status);

CREATE TABLE products (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	merchant_id INTEGER NOT NULL, 
	name VARCHAR(160) NOT NULL, 
	price_paise BIGINT NOT NULL, 
	price DECIMAL(12,2) GENERATED ALWAYS AS (price_paise / 100.0) STORED, 
	active BOOL NOT NULL DEFAULT 1, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_product_price CHECK (price_paise > 0 AND price_paise <= 999999999999), 
	FOREIGN KEY(merchant_id) REFERENCES merchants (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_products_merchant_active ON products (merchant_id, active);

CREATE INDEX ix_products_name ON products (name);

CREATE INDEX ix_products_merchant_id ON products (merchant_id);

CREATE TABLE order_items (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	quantity INTEGER NOT NULL, 
	unit_price_paise BIGINT NOT NULL, 
	unit_price DECIMAL(12,2) GENERATED ALWAYS AS (unit_price_paise / 100.0) STORED, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_item_quantity CHECK (quantity BETWEEN 1 AND 1000), 
	CONSTRAINT ck_item_price CHECK (unit_price_paise > 0), 
	CONSTRAINT uq_order_product UNIQUE (order_id, product_id), 
	FOREIGN KEY(order_id) REFERENCES orders (id), 
	FOREIGN KEY(product_id) REFERENCES products (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_order_items_order_id ON order_items (order_id);

CREATE TABLE payment_requests (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_id INTEGER NOT NULL, 
	merchant_id INTEGER NOT NULL, 
	amount_paise BIGINT NOT NULL, 
	amount DECIMAL(12,2) GENERATED ALWAYS AS (amount_paise / 100.0) STORED, 
	idempotency_key VARCHAR(128) NOT NULL, 
	status VARCHAR(20) NOT NULL DEFAULT 'PENDING', 
	expires_at DATETIME NOT NULL, 
	transaction_id VARCHAR(128), 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_request_amount CHECK (amount_paise > 0), 
	FOREIGN KEY(order_id) REFERENCES orders (id), 
	FOREIGN KEY(merchant_id) REFERENCES merchants (id), 
	UNIQUE (idempotency_key), 
	UNIQUE (transaction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_payment_requests_expiry ON payment_requests (expires_at);

CREATE INDEX ix_payment_requests_order_id ON payment_requests (order_id);

CREATE INDEX ix_payment_requests_merchant_status ON payment_requests (merchant_id, status);

CREATE TABLE payment_transactions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	transaction_id VARCHAR(128) NOT NULL, 
	payment_request_id INTEGER NOT NULL, 
	merchant_id INTEGER NOT NULL, 
	amount_paise BIGINT NOT NULL, 
	amount DECIMAL(12,2) GENERATED ALWAYS AS (amount_paise / 100.0) STORED, 
	outcome VARCHAR(20) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_transaction_amount CHECK (amount_paise > 0), 
	UNIQUE (transaction_id), 
	FOREIGN KEY(payment_request_id) REFERENCES payment_requests (id), 
	FOREIGN KEY(merchant_id) REFERENCES merchants (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_transactions_merchant_created ON payment_transactions (merchant_id, created_at);

CREATE INDEX ix_payment_transactions_payment_request_id ON payment_transactions (payment_request_id);

CREATE TABLE verification_results (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	payment_request_id INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	reason VARCHAR(255) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	FOREIGN KEY(payment_request_id) REFERENCES payment_requests (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX ix_verification_request_history ON verification_results (payment_request_id, created_at);

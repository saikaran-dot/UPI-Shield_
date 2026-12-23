-- Fictional UPI Shield sandbox data. Run ONCE on a fresh schema.
USE upi_shield_db;
START TRANSACTION;
INSERT INTO users (id,email,display_name,role,status) VALUES
 (1,'owner1@example.invalid','Aarav Demo','MERCHANT','ACTIVE'),
 (2,'owner2@example.invalid','Meera Demo','MERCHANT','ACTIVE'),
 (3,'buyer@example.invalid','Sample Buyer','CUSTOMER','ACTIVE');
INSERT INTO merchants (id,name,upi_id,owner_user_id,status) VALUES
 (1,'Bengaluru Tech Essentials','techdemo@shieldtest',1,'ACTIVE'),
 (2,'Green Leaf Lifestyle','greendemo@shieldtest',2,'ACTIVE');
INSERT INTO products (id,merchant_id,name,price_paise,active) VALUES
 (1,1,'Wireless Headphones',249900,1),
 (2,1,'USB-C Charging Cable',49900,1),
 (3,1,'Smart Desk Lamp',179900,1),
 (4,1,'Laptop Sleeve',89900,1),
 (5,2,'Reusable Water Bottle',69900,1),
 (6,2,'Organic Cotton Tote',39900,1);
INSERT INTO coupons (id,merchant_id,code,percent_off,expires_at) VALUES
 (1,1,'SHIELD10',10,'2030-12-31 23:59:59'),
 (2,2,'GREEN15',15,'2030-12-31 23:59:59');
-- Order 1: 2 x cable (998.00) less 10% (99.80) = 898.20.
-- Order 2: 1 x headphones = 2499.00.
-- Order 3: 1 x bottle = 699.00.
INSERT INTO orders (id,merchant_id,user_id,amount_paise,discount_paise,status) VALUES
 (1,1,3,89820,9980,'PAID'),
 (2,1,3,249900,0,'CREATED'),
 (3,2,3,69900,0,'CREATED');
INSERT INTO order_items (id,order_id,product_id,quantity,unit_price_paise) VALUES
 (1,1,2,2,49900), (2,2,1,1,249900), (3,3,5,1,69900);
INSERT INTO payment_requests (id,order_id,merchant_id,amount_paise,idempotency_key,status,expires_at,transaction_id) VALUES
 (1,1,1,89820,'seed-paid-order-1','VERIFIED','2030-12-31 23:59:59','seed_tx_success_001'),
 (2,2,1,249900,'seed-pending-order-2','PENDING','2030-12-31 23:59:59',NULL),
 (3,3,2,69900,'seed-failed-order-3','FAILED','2030-12-31 23:59:59',NULL);
INSERT INTO payment_transactions (id,transaction_id,payment_request_id,merchant_id,amount_paise,outcome) VALUES
 (1,'seed_tx_success_001',1,1,89820,'SUCCESS'),
 (2,'seed_tx_failed_003',3,2,69900,'FAILED');
INSERT INTO verification_results (id,payment_request_id,status,reason) VALUES
 (1,1,'PENDING','Awaiting authoritative provider confirmation'),
 (2,1,'VERIFIED','Sandbox provider confirmed matching transaction'),
 (3,2,'PENDING','Awaiting authoritative provider confirmation'),
 (4,3,'SUSPICIOUS','Provider merchant mismatch detected'),
 (5,3,'FAILED','Provider reported failure');
INSERT INTO quiz_questions (id,question,option_a,option_b,option_c,option_d,correct_option,explanation,active) VALUES
(1,'A buyer shows a payment screenshot. What confirms payment?','The screenshot','An authoritative provider record','A typed transaction ID','A chat message','B','Only authoritative provider or sandbox confirmation establishes payment.',1),
(2,'Someone says scan a QR code and enter your PIN to receive money. What should you do?','Enter the PIN','Share your OTP','Decline and verify independently','Send a test payment','C','Entering a UPI PIN normally authorizes an outgoing payment.',1),
(3,'An unexpected collect request arrives. What is safest?','Approve it','Ignore the amount','Forward your PIN','Decline unless you intended to pay','D','A collect request may authorize funds leaving your account.',1),
(4,'A seller asks for a fee to release your refund. What next?','Pay quickly','Use verified merchant support','Share your banking password','Install remote access','B','Refunds should be checked through trusted merchant channels.',1),
(5,'An SMS link threatens immediate account suspension. What next?','Open your official app independently','Tap the short link','Share the OTP','Reply with card details','A','Avoid unexpected links and use your known official provider app.',1),
(6,'A caller claiming to be support asks for screen sharing. What next?','Install their app','Read out your PIN','End the call and contact official support','Approve all prompts','C','Never grant unverified callers remote access.',1),
(7,'Which item must never be shared with a stranger?','Product name','Order number','Store opening hours','UPI PIN','D','UPI PINs are secret authorization credentials.',1),
(8,'The payee name differs from the intended merchant. What should you do?','Stop and verify the recipient','Pay anyway','Increase the amount','Ask for a screenshot','A','Confirm recipient identity before approving a transfer.',1),
(9,'A transaction remains pending. Should goods be released?','Always','Only after backend confirmation','If the buyer is friendly','If there is a reference number','B','Pending is not equivalent to a verified successful payment.',1),
(10,'What is a safe response to a suspicious payment link?','Enter credentials to test it','Forward it to everyone','Avoid it and report through official channels','Install unknown software','C','Use independently verified channels to report suspicious links.',1),
(11,'Why should a merchant calculate order totals on the server?','To prevent client amount tampering','To make screenshots nicer','To avoid receipts','To share customer PINs','A','Frontend totals can be modified, so server-side prices must be authoritative.',1),
(12,'What should you do after suspected UPI fraud?','Wait silently','Delete all evidence','Send more money','Contact your bank/provider promptly','D','Prompt reporting through trusted channels can help limit further harm.',1);
INSERT INTO quiz_attempts (id,user_id,question_id,selected_option,is_correct) VALUES (1,3,1,'B',1),(2,3,2,'C',1);
INSERT INTO audit_logs (id,actor_user_id,merchant_id,action,entity_type,entity_id,details) VALUES
 (1,1,1,'SANDBOX_SEED','order','1','{"environment":"sandbox","result":"VERIFIED"}'),
 (2,NULL,2,'SANDBOX_SEED','payment_request','3','{"environment":"sandbox","result":"FAILED"}');
INSERT INTO webhook_events (id,event_id) VALUES (1,'seed_evt_success_001'),(2,'seed_evt_failed_003');
COMMIT;

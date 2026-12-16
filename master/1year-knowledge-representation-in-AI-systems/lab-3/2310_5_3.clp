(deffacts initial-order
  (order-received)
  (payment-received)
  (product-available)
  (customer-data-provided)
  (delivery-selected))


; R1: (a)(d)(e) => (p) [6000]
(defrule arrange-delivery
  (declare (salience 6000))
  (order-received)
  (customer-data-provided)
  (delivery-selected)
  =>
  (assert (delivery-arranged)))


; R2: (b)(c) => (m) [7000]
(defrule reserve-product
  (declare (salience 7000))
  (payment-received)
  (product-available)
  =>
  (assert (product-reserved)))


; R3: (d)(a) => (n) [7000]
(defrule confirm-order
  (declare (salience 7000))
  (customer-data-provided)
  (order-received)
  =>
  (assert (order-confirmed)))


; R4: (e)(d)(c) => (r) [6000]
(defrule prepare-shipping-documents
  (declare (salience 6000))
  (delivery-selected)
  (customer-data-provided)
  (product-available)
  =>
  (assert (shipping-documents-prepared)))


; R5: (b)(n) => (s) [7000]
(defrule issue-receipt
  (declare (salience 7000))
  (payment-received)
  (order-confirmed)
  =>
  (assert (receipt-issued)))


; R6: (n)(p)(r) => (t) [7000]
(defrule prepare-order-for-shipping
  (declare (salience 7000))
  (order-confirmed)
  (delivery-arranged)
  (shipping-documents-prepared)
  =>
  (assert (order-ready-to-ship)))
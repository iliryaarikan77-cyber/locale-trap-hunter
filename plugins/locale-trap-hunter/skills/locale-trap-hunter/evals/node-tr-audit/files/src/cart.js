// Sellers type prices into the admin form, e.g. "1.249,90".
export function priceFromForm(input) {
  const price = parseFloat(input);
  if (Number.isNaN(price) || price <= 0) throw new Error('invalid price');
  return price;
}

// Payload sent to the payment provider (expects a plain decimal string like "1249.90").
export function paymentPayload(order) {
  const total = order.items.reduce((sum, i) => sum + i.price * i.qty, 0);
  return { orderId: order.id, amount: total.toLocaleString(), currency: 'TRY' };
}

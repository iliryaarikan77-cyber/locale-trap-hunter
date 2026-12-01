// Checkout form: full name of the recipient.
export function isValidFullName(name) {
  return /^[a-zA-Z]+( [a-zA-Z]+)+$/.test(name.trim());
}

// Coupon codes are ASCII upper-case, e.g. "WELCOME10".
export function isCouponCode(code) {
  return /^[A-Z0-9]{4,12}$/.test(code);
}

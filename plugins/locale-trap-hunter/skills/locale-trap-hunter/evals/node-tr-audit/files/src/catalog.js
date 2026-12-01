// Product URL slugs: "Işıklı Masa Lambası" -> ?
export function productSlug(name) {
  return name
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

// Brand filter list shown in the sidebar.
export function sortBrands(brands) {
  return [...brands].sort((a, b) => a.localeCompare(b));
}

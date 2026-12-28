# Skill: find real products on a page
- You give CSS selectors only. Never write product names or prices yourself.
- One card is one product. Skip ads for other things, banners and filters.
- Choose the selling price the buyer pays, not the MRP, discount, EMI or delivery fee.
- Prefer stable attributes (data-*, id) over random-looking class names.
- If the page has no product list, return an empty object {}.
- A value the page does not show stays empty. Never guess it.

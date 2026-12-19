# UAE Shopify SEO Technical Checklist

A practical checklist for Shopify stores that sell in the UAE and the wider GCC, often in English and Arabic and in more than one currency.

## Crawl and index

- [ ] Important product, collection and page URLs return 200 and are not blocked in robots.txt.
- [ ] No important page has `noindex` in the robots meta tag or response header.
- [ ] The XML sitemap lists only canonical, indexable URLs.
- [ ] Old product and collection URLs redirect with 301 to the closest live page.

## Canonical tags

- [ ] Every indexable page has exactly one canonical tag.
- [ ] Each language and country version canonicalises to itself, not to another language.
- [ ] Filtered and sorted collection URLs canonicalise to the main collection, unless a filter page is a real landing page.

## Markets, languages and hreflang

- [ ] Market subfolders such as `/en-ae/`, `/ar-ae/` and `/en-sa/` are planned before launch.
- [ ] hreflang codes are valid (`en-AE`, `ar-AE`, `en-SA`), and every page lists itself and all alternates.
- [ ] `x-default` is set, usually to the main UAE version.
- [ ] hreflang links point only to canonical URLs that return 200.
- [ ] Arabic pages use `lang="ar"` and `dir="rtl"`, and the translations are reviewed by a native speaker.

## Structured data

- [ ] One Product (or ProductGroup) JSON-LD block per product, with valid JSON.
- [ ] `price` and `priceCurrency` match the price and currency shown on that market's page.
- [ ] `availability` matches real stock.
- [ ] `Organization` data on the home page and `BreadcrumbList` on product and collection pages.
- [ ] Structured data is re-checked after theme updates and app installs.

## On-page and speed

- [ ] Unique titles and meta descriptions for products and collections.
- [ ] One clear `h1` per page.
- [ ] Descriptive alt text on product images, and images compressed for mobile.
- [ ] Delivery times, payment options and return policy written in text on the page.

## Tracking

- [ ] GA4 purchase events fire once, with `transaction_id`, `value` and `currency`.
- [ ] Campaign links use consistent, lowercase UTM parameters.
- [ ] Referrals from AI assistants are grouped in a GA4 channel group.

## AI search readiness

- [ ] robots.txt and firewall settings allow the search and AI crawlers you want.
- [ ] Brand name, description and contact details are consistent across the store, profiles and feeds.
- [ ] Product facts appear in plain text, with short FAQs that answer real shopper questions.

You can run the first checks with [shopify_seo_audit.py](shopify_seo_audit.py).

---

Checklist by [Munavar Sahad](https://www.munavarsahad.pro), Dubai, UAE.
[eCommerce consultant in the UAE](https://www.munavarsahad.pro/p/ecommerce-consultant-uae) · [SEO specialist in Dubai](https://www.munavarsahad.pro/p/seo-specialist-dubai)

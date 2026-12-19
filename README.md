# shopify-seo-audit

A small, zero-dependency Python tool that checks Shopify and other store pages for common technical SEO problems. It works from the command line, reads a list of URLs, and can write a CSV report.

It was built for the checks that come up again and again on UAE and GCC online stores: missing or conflicting canonical tags, hreflang mistakes on English and Arabic market pages, product structured data with a missing price or currency, and pages that are accidentally set to noindex.

## What it checks

For each page:

- HTTP status and redirects (non-200 pages are reported and not parsed)
- Title and meta description: missing, too short or too long
- Canonical tag: missing, more than one, or pointing to another URL
- `noindex` in the robots meta tag or the `X-Robots-Tag` header
- hreflang: invalid codes, duplicate codes, missing `x-default`, and whether the set references the page itself
- JSON-LD: invalid JSON, number of Product blocks, and Product or Offer fields (`name`, `image`, `price`, `priceCurrency`, `availability`)
- `lang` attribute on the `html` tag, number of `h1` tags, images without alt text
- Response time and HTML size

Issues are things that usually need fixing. Notes are things worth a look.

## Requirements

Python 3.8 or newer. No packages to install.

## Usage

Check one page:

```bash
python3 shopify_seo_audit.py https://example.ae/en-ae/products/oud-perfume
```

Check a list of URLs and save a CSV report:

```bash
python3 shopify_seo_audit.py --file urls.example.txt --csv report.csv --delay 2
```

Check a page you saved from the browser (useful when a store blocks automated requests):

```bash
python3 shopify_seo_audit.py --html saved-page.html --url https://example.ae/products/oud-perfume
```

Print JSON instead of text:

```bash
python3 shopify_seo_audit.py https://example.ae/ --json
```

The script exits with code 1 when any issue is found, so it can be used in a simple check before a launch.

## Example output

```text
https://example.ae/products/oud-perfume  [status 200]
  title: Perfume (7 chars)
  canonical: https://example.ae/collections/perfumes
  hreflang: english-uae ar-AE
  JSON-LD: Product
  ISSUE: Missing meta description
  ISSUE: Page is noindex
  ISSUE: 2 canonical tags
  ISSUE: Invalid hreflang code 'english-uae'
  ISSUE: hreflang set does not reference this page
  ISSUE: Offer missing price
  ISSUE: Offer missing priceCurrency
```

## Tests

```bash
python3 -m unittest -v
```

The tests use the two sample pages in `fixtures/`.

## Limits

- It checks the HTML the server returns. Content added later by JavaScript is not seen.
- hreflang return links between pages are not compared across the whole site. Crawl the language versions together and compare the codes in the CSV.
- Some stores rate limit automated requests. Use `--delay` or audit saved HTML files.
- It is a first check, not a full SEO audit.

## UAE Shopify SEO checklist

See [CHECKLIST.md](CHECKLIST.md) for a practical technical SEO checklist for Shopify stores selling in the UAE and GCC.

## About

Made by [Munavar Sahad](https://www.munavarsahad.pro), an eCommerce, SEO, Digital Marketing & AI Automation Specialist in Dubai, UAE, and a Shopify Development Partner serving businesses across the UAE.

- [eCommerce consultant in the UAE](https://www.munavarsahad.pro/p/ecommerce-consultant-uae)
- [SEO specialist in Dubai](https://www.munavarsahad.pro/p/seo-specialist-dubai)
- [Shopify expert in Dubai](https://www.munavarsahad.pro/p/shopify-expert-dubai)

## License

MIT

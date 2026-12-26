GLOBIFYTRADE CONTACT + DPDP INTEGRATION PATCH

Contents:
- contact.html (replace the existing root-level contact.html)
- assets/dpdp-consent.js (upload to root/assets/)
- assets/dpdp-consent.css (upload to root/assets/)

Important:
1. Keep your edited privacy-policy.html, dpdp-notice.html and data-rights.html in the repository root. This patch deliberately does not overwrite those files.
2. Check those legal pages for placeholders and verify the proprietor's full legal name and business postal address against official records.
3. Update the Privacy Policy and Privacy Notice to name FormSubmit as the contact-form delivery provider, because the contact form submits to FormSubmit and FormSubmit forwards submissions to info@globifytrade.com. Review the provider's privacy terms before publishing.
4. The contact form now uses a normal HTTPS POST request and redirects to the existing GitHub Pages thank-you URL without putting enquiry fields in the URL.
5. FormSubmit may require first-use email confirmation for the recipient address before submissions are delivered.
6. Remove any other direct GA4 / gtag.js snippets from every other page (index, about, products, enquiry, blog pages, etc.). Keep Google Search Console verification code. The consent script only controls GA4 on pages where it is loaded.
7. Upload the assets folder into the repository root; do not place it inside another nested folder.
8. Test on the live site in a private/incognito browser: accept and reject analytics, confirm the GA tag only loads after acceptance, submit a test contact form, and confirm the thank-you redirect works.

This integration is not a legal compliance certification. The live form provider, retention practice, security controls, and policy wording need business verification and legal review.

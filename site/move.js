// The site moved from openrattles.com to openrattle.org (December 2026).
// A visit to the old name goes to the same page on the new one.
if (/(^|\.)openrattles\.com$/.test(location.hostname)) {
  location.replace("https://openrattle.org" + location.pathname + location.search + location.hash);
}

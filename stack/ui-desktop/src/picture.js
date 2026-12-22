// Added to the page by `ui_desktop::picture`: tells the program when there is something to take a picture of.
async function ready() {
    // The app has drawn its first state once this module has run.
    await import("/__app/desktop.js");
    if (document.readyState !== "complete") await new Promise(done => addEventListener("load", done, {once: true}));
    await Promise.all([...document.images].map(image => {
        image.loading = "eager"; // nothing scrolls a picture to a lazy one
        return image.decode().catch(() => {}); // a broken image is drawn as one
    }));
    document.body.getBoundingClientRect(); // the layout asks for the fonts
    await document.fonts.ready;
}

const tell = how => fetch("/__app/" + how, {method: "POST"});
// A frame can show this page too, and only the page itself is pictured.
if (window === window.top) ready().then(() => tell("picture"), () => tell("no-picture"));

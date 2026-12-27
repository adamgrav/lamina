// Each sample is inert text. Never insert an input or a returned value as HTML.
export const samples = [
  {
    name: "Article",
    html: `<nav><a href="/">Home</a></nav>
<article id="story">
  <h1>Field notes</h1>
  <p>Visit
    <a href="/a?t=1&amp;v=2">the archive</a>
    for the full series.</p>
  <aside id="promo">Subscribe</aside>
  <p>Next stop: <a href="/b">Kyoto</a></p>
</article>
<footer>More stories</footer>`,
    fields: { content_id: "story", skip_id: "promo" },
    hint: "Clear the skip ID to bring “Subscribe” back into the article."
  },
  {
    name: "Nested list",
    html: `<ul>
  <li id="post">Northern trails
    <ul>
      <li><a href="/ridge">Ridge</a>
      <li><a href="/lake">Lake</a>
    </ul>
  <li>Members only
    <input type="password">
    <a href="/join">Join</a>
</ul>`,
    fields: { content_id: "post" },
    hint: "The inner list stays in the post. The next outer item ends it, even without a closing tag."
  },
  {
    name: "Form",
    html: `<form id="access">
  <label>Member pass</label>
  <input type="password">
  <input name="pin">
  <img src="/logo.svg">
  <img src="/card/front.png">
  <img src="/card/back.png">
  <a href="/help">Get help</a>
</form>`,
    fields: { content_id: "access", code_name: "pin", preferred_image: "/card/" },
    hint: "In More selectors, choose the last matching image. Input values are never returned."
  },
  {
    name: "Missing ID",
    html: `<header>Reading list</header>
<section id="shelf">
  <a href="/atlas">Atlas</a>
</section>
<footer>Contact</footer>`,
    fields: { content_id: "books" },
    hint: "Change the content ID from “books” to “shelf” to limit the result to one section."
  }
]

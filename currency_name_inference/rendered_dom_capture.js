// Run this after the CBG page has finished rendering.
// It traverses the rendered DOM and captures all elements, text nodes and li[id] items.
(() => {
  const skipTags = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "SVG", "CANVAS"]);
  const textNodes = [];
  const elements = [];
  const liItems = [];

  function clean(text) {
    return String(text || "").replace(/\s+/g, " ").trim();
  }

  function cssPath(element) {
    const parts = [];
    let current = element;
    while (current && current.nodeType === Node.ELEMENT_NODE && current !== document.documentElement) {
      const tag = current.tagName.toLowerCase();
      const id = current.id ? `#${current.id}` : "";
      parts.unshift(`${tag}${id}`);
      current = current.parentElement;
    }
    return parts.join(">");
  }

  function nearestSectionTitle(element) {
    const section = element.closest("section");
    if (!section) return "";
    const heading = section.querySelector("h1,h2,h3,h4,.title,.section-title");
    return clean(heading && heading.textContent);
  }

  for (const element of document.body.querySelectorAll("*")) {
    if (skipTags.has(element.tagName)) continue;
    const text = clean(element.textContent);
    const item = {
      tag: element.tagName.toLowerCase(),
      id: element.id || "",
      className: element.className || "",
      path: cssPath(element),
      text,
    };
    elements.push(item);
    if (element.tagName === "LI" && element.id) {
      liItems.push({
        ...item,
        sectionTitle: nearestSectionTitle(element),
      });
    }
  }

  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      const parent = node.parentElement;
      if (!parent || skipTags.has(parent.tagName)) return NodeFilter.FILTER_REJECT;
      const text = clean(node.nodeValue);
      if (!text) return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    },
  });
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const parent = node.parentElement;
    textNodes.push({
      path: parent ? cssPath(parent) : "",
      text: clean(node.nodeValue),
    });
  }

  function collectAssetSections() {
    const root = document.querySelector("div.product-content.content-asset");
    if (!root) {
      return { found: false, html: "", modules: [] };
    }
    const modules = [];
    for (const module of root.querySelectorAll("div.module")) {
      const title = module.querySelector("div.title");
      const sections = [];
      for (const section of module.querySelectorAll("section")) {
        const sectionElements = [];
        for (const element of section.querySelectorAll("*")) {
          if (skipTags.has(element.tagName)) continue;
          sectionElements.push({
            tag: element.tagName.toLowerCase(),
            id: element.id || "",
            className: element.className || "",
            path: cssPath(element),
            text: clean(element.textContent),
          });
        }
        sections.push({
          path: cssPath(section),
          html: section.outerHTML,
          text: clean(section.textContent),
          elements: sectionElements,
        });
      }
      modules.push({
        title: clean(title && title.textContent),
        path: cssPath(module),
        html: module.outerHTML,
        text: clean(module.textContent),
        sections,
      });
    }
    return { found: true, html: root.outerHTML, modules };
  }

  const payload = {
    url: location.href,
    captured_at: new Date().toISOString(),
    html: document.documentElement.outerHTML,
    elements,
    nodes: textNodes,
    liItems,
    assetContent: collectAssetSections(),
  };
  console.log(JSON.stringify(payload, null, 2));
  return payload;
})();

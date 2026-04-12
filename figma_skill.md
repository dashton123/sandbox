Here's the full reusable skill document. Copy this as a markdown file and load it whenever you're working in Figma Slides:

---

# Figma Slides — JavaScript API Skill Reference

## Overview

Figma Slides exposes the full Figma Plugin API on `window.figma` inside the browser console / `javascript_tool`. This allows programmatic creation, reading, editing, and deletion of slides and all their contents. The API is accessible without installing a plugin — it lives on the page globally.

**Key facts:** `figma.editorType === "slides"`, `figma.apiVersion === "1.0.0"`, slides are always 1920×1080. Top-level `await` is not supported; use `.then()` chains for async calls.

---

## 1. Document Tree Structure

```
DOCUMENT  (figma.root)
└── PAGE  (figma.currentPage)
    └── SLIDE_GRID  (the "Presentation" container)
        ├── SLIDE_ROW
        │   ├── SLIDE  (1920×1080)
        │   │   ├── FRAME / TEXT / RECTANGLE / INSTANCE / GROUP / VECTOR / ELLIPSE / ...
        │   ├── SLIDE ...
        └── SLIDE_ROW
            ├── SLIDE ...
```

Access the tree: `figma.root` → `figma.currentPage` → `.children[0]` (SLIDE_GRID) → `.children` (SLIDE_ROWs) → `.children` (SLIDEs).

---

## 2. Reading & Navigating

### Get the slide grid (ordered 2D array)

```js
const grid = figma.getSlideGrid(); // SlideNode[][]
// grid[rowIndex][colIndex] gives you each slide in presentation order
```

### Get any node by ID

```js
const node = figma.getNodeById('24016:343');
```

### Find nodes inside a parent

```js
parent.findAll(n => n.type === 'TEXT');                           // all matching descendants
parent.findOne(n => n.name === 'Primary Title');                  // first match
parent.findChildren(n => n.type === 'FRAME');                     // direct children only
parent.findAllWithCriteria({ types: ['TEXT','INSTANCE'] });       // by type array
```

### Selection

```js
figma.currentPage.selection;                  // read current selection (array)
figma.currentPage.selection = [node1, node2]; // set selection
```

### Viewport / navigation

```js
figma.viewport.center;                         // { x, y }
figma.viewport.zoom;                           // number
figma.viewport.bounds;                         // { x, y, width, height }
figma.viewport.scrollAndZoomIntoView([node]);  // navigate to node
figma.viewport.slidesView;                     // "single-slide" | other modes
figma.viewport.canvasView;                     // "single-asset" | other modes
```

### File metadata

```js
figma.fileKey;        // string — the file's unique key
figma.editorType;     // "slides"
figma.currentUser;    // { id, name, photoUrl, color, sessionId }
figma.activeUsers;    // array of users
```

---

## 3. Slide Management

### Create a blank slide

```js
const slide = figma.createSlide(); // 1920×1080, appended to last row
```

### Create a new row

```js
const row = figma.createSlideRow(); // empty row added to SLIDE_GRID
```

### Clone / duplicate a slide (preserves all children, styles, instances)

```js
const clone = existingSlide.clone();
```

### Insert a slide at a specific position

```js
const row = figma.getNodeById(rowId);
row.insertChild(index, slideNode); // index = position within that row (0-based)
```

### Rearrange the entire grid

```js
const grid = figma.getSlideGrid();
// Rearrange the 2D array of SlideNode references...
figma.setSlideGrid(newGrid); // pass the rearranged SlideNode[][]
```

### Remove a slide

```js
slide.remove();
```

### Skip a slide in presentation mode

```js
slide.isSkippedSlide = true;  // skip
slide.isSkippedSlide = false; // un-skip
```

---

## 4. Text Editing

### ⚠️ CRITICAL: Load fonts before any text mutation

```js
// Single font
figma.loadFontAsync({ family: "FontName", style: "Regular" }).then(() => {
  textNode.characters = "New text";
});

// All fonts in a mixed-style text node
const segments = textNode.getStyledTextSegments(['fontName']);
Promise.all(segments.map(s => figma.loadFontAsync(s.fontName))).then(() => {
  // safe to edit
});
```

### Set full text

```js
textNode.characters = "Replacement text";
```

### Insert / delete characters

```js
textNode.insertCharacters(index, "new text");  // insert at character position
textNode.deleteCharacters(startIndex, endIndex); // delete range
```

### Global text properties (writable)

```js
textNode.fontName        = { family: "...", style: "..." }; // uniform font
textNode.fontSize        = 48;
textNode.textAlignHorizontal = 'LEFT';    // LEFT | CENTER | RIGHT | JUSTIFIED
textNode.textAlignVertical   = 'TOP';     // TOP | CENTER | BOTTOM
textNode.textAutoResize  = 'HEIGHT';      // NONE | HEIGHT | WIDTH_AND_HEIGHT | TRUNCATE
textNode.textTruncation  = 'DISABLED';    // DISABLED | ENDING
textNode.maxLines        = 3;
textNode.letterSpacing   = { unit: 'PERCENT', value: -3 };
textNode.lineHeight      = { unit: 'PERCENT', value: 120 };
textNode.paragraphIndent = 20;
textNode.paragraphSpacing = 12;
textNode.textCase        = 'ORIGINAL';    // ORIGINAL | UPPER | LOWER | TITLE
textNode.textDecoration  = 'NONE';        // NONE | UNDERLINE | STRIKETHROUGH
textNode.hyperlink       = { type: 'URL', value: 'https://...' };
textNode.textStyleId     = styleId;       // apply a text style
textNode.fillStyleId     = paintStyleId;  // text color from style
textNode.fills           = [figma.util.solidPaint('#FF0000')]; // direct color
textNode.opacity         = 0.8;
```

### Range-based styling (apply to substring)

All range methods take `(startIndex, endIndex, value)`:

```js
textNode.setRangeFontName(0, 10, { family: "...", style: "Bold" });
textNode.setRangeFontSize(0, 10, 32);
textNode.setRangeFills(0, 10, [figma.util.solidPaint('#0000FF')]);
textNode.setRangeTextCase(0, 10, 'UPPER');
textNode.setRangeTextDecoration(0, 10, 'UNDERLINE');
textNode.setRangeLetterSpacing(0, 10, { unit: 'PERCENT', value: -5 });
textNode.setRangeLineHeight(0, 10, { unit: 'PERCENT', value: 130 });
textNode.setRangeHyperlink(0, 10, { type: 'URL', value: '...' });
textNode.setRangeListOptions(0, 10, { type: 'UNORDERED' }); // NONE | ORDERED | UNORDERED
textNode.setRangeIndentation(0, 10, 1);
textNode.setRangeTextStyleId(0, 10, styleId);
textNode.setRangeFillStyleId(0, 10, paintStyleId);
textNode.setRangeParagraphSpacing(0, 10, 16);
textNode.setRangeParagraphIndent(0, 10, 24);
```

### Read styled segments

```js
const segments = textNode.getStyledTextSegments([
  'fontName','fontSize','fontWeight','fills','textCase',
  'textDecoration','letterSpacing','lineHeight','hyperlink',
  'listOptions','indentation','openTypeFeatures'
]);
// → [{ start, end, characters, fontName, fontSize, ... }, ...]
```

---

## 5. Search & Replace

### Search text across all slides

```js
function searchText(query) {
  const pres = figma.currentPage.children[0];
  return pres.findAll(n => n.type === 'TEXT')
    .filter(t => t.characters.toLowerCase().includes(query.toLowerCase()))
    .map(t => {
      let s = t; while (s && s.type !== 'SLIDE') s = s.parent;
      return { nodeId: t.id, text: t.characters, slideName: s?.name, slideId: s?.id };
    });
}
```

### Replace text (load all fonts first)

```js
function replaceInNode(textNode, search, replace) {
  const segments = textNode.getStyledTextSegments(['fontName']);
  return Promise.all(segments.map(s => figma.loadFontAsync(s.fontName))).then(() => {
    const re = new RegExp(search.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
    textNode.characters = textNode.characters.replace(re, replace);
  });
}
```

### Batch replace across all slides

```js
function replaceAll(search, replace) {
  const pres = figma.currentPage.children[0];
  const hits = pres.findAll(n => n.type === 'TEXT')
    .filter(t => t.characters.toLowerCase().includes(search.toLowerCase()));
  return Promise.all(hits.map(t => replaceInNode(t, search, replace))).then(() => {
    figma.commitUndo();
    return hits.length;
  });
}
```

---

## 6. Creating Content

### Text node

```js
figma.loadFontAsync({ family: "...", style: "Regular" }).then(() => {
  const t = figma.createText();
  t.fontName = { family: "...", style: "Regular" };
  t.characters = "Hello";
  t.fontSize = 24;
  t.fills = [figma.util.solidPaint('#000000')];
  targetSlide.appendChild(t);
  t.x = 120; t.y = 200;
});
```

### Shapes

```js
const rect = figma.createRectangle();
rect.resize(400, 300);
rect.fills = [figma.util.solidPaint('#FF0000')];
rect.cornerRadius = 12;

const ellipse = figma.createEllipse();
const line = figma.createLine();
const polygon = figma.createPolygon();
const star = figma.createStar();
const vector = figma.createVector();
```

### Frame (container / auto-layout)

```js
const f = figma.createFrame();
f.layoutMode = 'VERTICAL';           // VERTICAL | HORIZONTAL | NONE
f.primaryAxisSizingMode = 'AUTO';    // AUTO | FIXED
f.counterAxisSizingMode = 'FIXED';   // AUTO | FIXED
f.resize(500, 300);
f.itemSpacing = 12;
f.paddingLeft = 20; f.paddingTop = 20; f.paddingRight = 20; f.paddingBottom = 20;
f.fills = [];                         // transparent
f.counterAxisAlignItems = 'CENTER';   // MIN | CENTER | MAX | BASELINE
f.primaryAxisAlignItems = 'MIN';      // MIN | CENTER | MAX | SPACE_BETWEEN
```

### SVG import

```js
const svgNode = figma.createNodeFromSvg('<svg>...</svg>');
targetSlide.appendChild(svgNode);
```

### Image (set as fill on a rectangle)

```js
figma.createImageAsync(url).then(image => {
  const rect = figma.createRectangle();
  rect.resize(800, 450);
  rect.fills = [{ type: 'IMAGE', imageHash: image.hash, scaleMode: 'FILL' }];
  // scaleMode: FILL | FIT | CROP | TILE
  targetSlide.appendChild(rect);
});
```

### Read an existing image

```js
const img = figma.getImageByHash(hashString);
img.hash;             // string
img.getBytesAsync();  // → Uint8Array
img.getSizeAsync();   // → { width, height }
```

---

## 7. Slide Properties (Writable)

These apply to SLIDE nodes (which extend FRAME):

```js
slide.name                  // string
slide.isSkippedSlide        // boolean — skip in presentation
slide.backgrounds           // Paint[] — slide background
slide.backgroundStyleId     // string — background style reference
slide.fills                 // Paint[] (same as backgrounds for slides)
slide.opacity               // 0–1
slide.clipsContent          // boolean
slide.locked                // boolean
slide.expanded              // boolean — expanded in layers panel

// Layout (auto-layout on the slide itself)
slide.layoutMode            // 'NONE' | 'VERTICAL' | 'HORIZONTAL'
slide.itemSpacing           // number
slide.paddingLeft / Right / Top / Bottom  // number
slide.primaryAxisAlignItems // 'MIN' | 'CENTER' | 'MAX' | 'SPACE_BETWEEN'
slide.counterAxisAlignItems // 'MIN' | 'CENTER' | 'MAX' | 'BASELINE'

// CSS Grid layout
slide.gridColumnCount / gridRowCount
slide.gridColumnGap / gridRowGap
slide.gridColumnSizes / gridRowSizes

// Effects
slide.effects               // Effect[]
slide.effectStyleId         // string

// Corner radius
slide.cornerRadius / bottomLeftRadius / bottomRightRadius / topLeftRadius / topRightRadius
```

---

## 8. Node Common Properties & Methods

These are shared by all SceneNode types (FRAME, TEXT, RECTANGLE, INSTANCE, etc.):

### Read-only

```js
node.id                     // string — unique node identifier
node.type                   // string — 'SLIDE' | 'TEXT' | 'FRAME' | 'INSTANCE' | ...
node.parent                 // parent node reference
node.removed                // boolean
node.absoluteBoundingBox    // { x, y, width, height }
node.absoluteRenderBounds   // includes effects/strokes
node.absoluteTransform      // [[a,b,tx],[c,d,ty]] matrix
node.width / node.height    // number
node.boundVariables         // variable bindings
```

### Writable

```js
node.name           = "...";
node.visible        = true;
node.locked         = false;
node.opacity        = 1;
node.blendMode      = 'NORMAL';  // NORMAL | MULTIPLY | SCREEN | OVERLAY | ...
node.rotation       = 45;        // degrees
node.x = 100; node.y = 200;     // position relative to parent
node.relativeTransform = [[1,0,x],[0,1,y]]; // affine transform
node.constraints    = { horizontal: 'MIN', vertical: 'MIN' }; // MIN|MAX|CENTER|STRETCH|SCALE
node.layoutAlign    = 'INHERIT'; // INHERIT | STRETCH | MIN | CENTER | MAX
node.layoutGrow     = 0;         // flex grow
node.layoutPositioning = 'AUTO'; // AUTO | ABSOLUTE
node.layoutSizingHorizontal = 'FIXED'; // FIXED | HUG | FILL
node.layoutSizingVertical   = 'FIXED';
```

### Methods on container nodes (SLIDE, FRAME, SLIDE_ROW, SLIDE_GRID)

```js
node.appendChild(child);
node.appendChildAt(child, index);   // SLIDE only — not on ROW
node.insertChild(index, child);
node.children;                       // readonly array
node.clone();
node.remove();
node.resize(w, h);
node.resizeWithoutConstraints(w, h);
node.findAll(predicate);
node.findOne(predicate);
node.findChildren(predicate);
node.findAllWithCriteria({ types: [...] });
```

---

## 9. Component Instances

Slides commonly contain INSTANCE nodes (e.g., Header, Footer from a shared library).

```js
instance.mainComponent;               // Component reference (may be remote)
instance.getMainComponentAsync();     // async version
instance.componentProperties;         // { propName: { type, value, ... } }
instance.setProperties({ key: val }); // set component properties
instance.swapComponent(component);    // swap to a different component
instance.detachInstance();            // detach → becomes a regular FRAME
instance.overrides;                   // [{ id, overriddenFields: string[] }]
instance.resetOverrides();            // reset all overrides to default
instance.removeOverrides();           // remove all overrides
instance.exposedInstances;            // nested exposed instances
instance.isExposedInstance;           // boolean
instance.variantProperties;           // variant-specific props
```

### Import a component from a library by key

```js
figma.importComponentByKeyAsync(componentKey).then(component => {
  const inst = component.createInstance();
  targetSlide.appendChild(inst);
});
figma.importComponentSetByKeyAsync(key);  // for component sets (variants)
figma.importStyleByKeyAsync(key);         // for styles
```

---

## 10. Styles

### Text styles

```js
figma.getLocalTextStyles();              // sync array
figma.getLocalTextStylesAsync();         // async
figma.createTextStyle();                 // create new
figma.getStyleById(styleId);             // get by ID
// Style object: { id, name, key, type, fontName, fontSize, letterSpacing, lineHeight, ... }
textNode.textStyleId = style.id;         // apply to a text node
```

### Paint styles

```js
figma.getLocalPaintStyles();
figma.createPaintStyle();
node.fillStyleId = style.id;
node.strokeStyleId = style.id;
```

### Grid / Effect styles

```js
figma.getLocalGridStyles();
figma.getLocalEffectStyles();
figma.createGridStyle();
figma.createEffectStyle();
```

### Style ordering

```js
figma.moveLocalTextStyleAfter(style, afterStyle);
figma.moveLocalPaintStyleAfter(style, afterStyle);
// Also: moveLocalGridStyleAfter, moveLocalEffectStyleAfter
// And folder variants: moveLocalTextFolderAfter, etc.
```

---

## 11. Variables & Themes

### Variables API (`figma.variables`)

```js
figma.variables.getVariableById(id);
figma.variables.getLocalVariables();
figma.variables.getLocalVariableCollections();
figma.variables.getVariableCollectionById(id);
figma.variables.createVariable(name, collectionId, resolvedType);
figma.variables.createVariableCollection(name);
figma.variables.createVariableAlias(variable);
figma.variables.importVariableByKeyAsync(key);
figma.variables.setBoundVariableForPaint(paint, field, variable);
// Variable object: { id, name, resolvedType, valuesByMode }
```

### Document themes (Slides-specific)

```js
figma.getDocumentThemes();       // sync
figma.getDocumentThemesAsync();  // async
// Returns: [{ id, name, variableCollectionId, variableIds, styleIds }]
```

### Theme bindings (global classes)

```js
const stlb = new SlideThemeLibBindings();
stlb.getThemeName(slideId);
stlb.mostUsedTemplateLibraryKey();
stlb.doesSlideDeckUseSameTheme();
stlb.numSlidesUsingTheme(themeId);
stlb.themeIdForAsset(nodeId);
stlb.getBlackColorVariableId(themeId);
stlb.getWhiteColorVariableId(themeId);
stlb.getThemeVarSetId(themeId);

const sab = new SlideAnimationBindings();
sab.getSlideTransition(slideId);
// → { type, duration, easingType, trigger: { type, delay } }
```

### Team library

```js
figma.teamLibrary.getAvailableLibraryVariableCollectionsAsync();
figma.teamLibrary.getVariablesInLibraryCollectionAsync(collectionKey);
```

---

## 12. Colors & Paints

### Utility helpers

```js
figma.util.solidPaint('#FF0000');         // → Paint object (solid fill)
figma.util.rgb('#00FF00');                // → { r, g, b } (0–1 range)
figma.util.rgba('#0000FF', 0.5);          // → { r, g, b, a }
figma.util.normalizeMarkdown("# Hi");     // normalize markdown string
```

### Setting fills / strokes

```js
node.fills = [figma.util.solidPaint('#FF0000')];
node.fills = [{ type: 'SOLID', color: { r: 1, g: 0, b: 0 }, opacity: 1 }];
node.fills = [{ type: 'IMAGE', imageHash: hash, scaleMode: 'FILL' }];
node.strokes = [figma.util.solidPaint('#000000')];
node.strokeWeight = 2;
node.strokeAlign = 'INSIDE'; // INSIDE | OUTSIDE | CENTER
```

---

## 13. Grouping & Boolean Operations

```js
figma.group(nodes, parent);               // group nodes
figma.ungroup(groupNode);                 // ungroup
figma.union(nodes, parent);               // boolean union
figma.subtract(nodes, parent);            // boolean subtract
figma.intersect(nodes, parent);           // boolean intersect
figma.exclude(nodes, parent);             // boolean exclude
figma.flatten(nodes, parent);             // flatten to single vector
figma.transformGroup(groupNode);          // convert group to frame
```

---

## 14. Undo, Saving, Notifications

```js
figma.commitUndo();                                  // create undo checkpoint
figma.triggerUndo();                                 // undo last action
figma.saveVersionHistoryAsync('description');         // save version
figma.notify("Message", { timeout: 3000 });          // toast notification → { cancel() }
```

---

## 15. Fonts

```js
figma.loadFontAsync({ family, style });               // REQUIRED before editing text
figma.listAvailableFontsAsync();                       // → [{ fontName: { family, style } }]
figma.hasMissingFont;                                  // boolean — file has missing fonts
```

---

## 16. Export

```js
node.exportAsync({ format: 'PNG', constraint: { type: 'SCALE', value: 2 } });
// format: 'PNG' | 'JPG' | 'SVG' | 'PDF'
// Returns Uint8Array
node.exportSettings;                                   // current export settings
```

---

## 17. Events

```js
figma.on('selectionchange', callback);
figma.on('currentpagechange', callback);
figma.once('selectionchange', callback);               // fires once
figma.off('selectionchange', callback);                // remove listener
```

---

## 18. Other Utilities

```js
figma.base64Encode(bytes);              // Uint8Array → string
figma.base64Decode(string);             // string → Uint8Array
figma.getHTMLString();                  // get HTML representation
figma.createNodeFromSvg(svgString);     // SVG → Frame with vector children
figma.createNodeFromJSXAsync(jsx);      // JSX → node
figma.moveNodesToCoord(nodes, { x, y });// move nodes to coordinate
figma.openExternal(url);                // open URL externally
figma.getSelectionColors();             // colors in current selection
figma.getFileThumbnailNode();           // thumbnail node
figma.loadAllPagesAsync();              // load all pages (for multi-page files)
figma.setCurrentPageAsync(page);        // switch pages
```

### Client storage (persists per-plugin per-file)

```js
figma.clientStorage.getAsync(key);
figma.clientStorage.setAsync(key, value);
figma.clientStorage.deleteAsync(key);
figma.clientStorage.keysAsync();
```

---

## 19. Node Type Reference

| Type                | Created With                 | Key Features                                       |
| ------------------- | ---------------------------- | -------------------------------------------------- |
| `SLIDE`             | `figma.createSlide()`        | 1920×1080, `isSkippedSlide`, `backgrounds`         |
| `SLIDE_ROW`         | `figma.createSlideRow()`     | Container for slides, `insertChild`                |
| `SLIDE_GRID`        | (auto-created)               | Top-level container, `findAll`                     |
| `FRAME`             | `figma.createFrame()`        | Auto-layout, `layoutMode`, `appendChild`           |
| `TEXT`              | `figma.createText()`         | `characters`, `insertCharacters`, range styling    |
| `RECTANGLE`         | `figma.createRectangle()`    | `cornerRadius`, image fills                        |
| `ELLIPSE`           | `figma.createEllipse()`      | `arcData` for arcs/pies                            |
| `LINE`              | `figma.createLine()`         | Simple line                                        |
| `POLYGON`           | `figma.createPolygon()`      | `pointCount`                                       |
| `STAR`              | `figma.createStar()`         | `pointCount`, `innerRadius`                        |
| `VECTOR`            | `figma.createVector()`       | `vectorPaths`, `vectorNetwork`                     |
| `INSTANCE`          | `component.createInstance()` | `swapComponent`, `setProperties`, `detachInstance` |
| `COMPONENT`         | (in libraries)               | `key`, `createInstance()`                          |
| `GROUP`             | `figma.group()`              | `figma.ungroup()` to dissolve                      |
| `BOOLEAN_OPERATION` | `figma.union()` etc.         | `booleanOperation` type                            |
| `SECTION`           | `figma.createSection()`      | Named section on canvas                            |
| `SHAPE_WITH_TEXT`   | (special)                    | `shapeType`, `text`                                |

---

## 20. Recipes

### Clone a template slide and customize

```js
const template = figma.getNodeById(templateSlideId);
const newSlide = template.clone();
newSlide.name = "My New Slide";

// Position it
const targetRow = figma.getNodeById(rowId);
targetRow.insertChild(desiredIndex, newSlide);

// Edit its text
const title = newSlide.findOne(n => n.type === 'TEXT' && n.name === 'Primary Title');
const segments = title.getStyledTextSegments(['fontName']);
Promise.all(segments.map(s => figma.loadFontAsync(s.fontName))).then(() => {
  title.characters = "New Title";
  figma.commitUndo();
});
```

### Get structured content of every slide

```js
function getDeckContent() {
  const grid = figma.getSlideGrid();
  return grid.flat().map(slide => ({
    name: slide.name, id: slide.id,
    texts: slide.findAll(n => n.type === 'TEXT').map(t => ({
      id: t.id, name: t.name, text: t.characters,
      style: t.fontName !== figma.mixed ? t.fontName : 'mixed',
      size: t.fontSize !== figma.mixed ? t.fontSize : 'mixed'
    })),
    images: slide.findAll(n => n.fills?.some?.(f => f.type === 'IMAGE')).map(n => ({
      id: n.id, name: n.name, hash: n.fills.find(f => f.type === 'IMAGE')?.imageHash
    })),
    instances: slide.findAll(n => n.type === 'INSTANCE').map(i => ({
      id: i.id, name: i.name, componentKey: i.mainComponent?.key
    }))
  }));
}
```

### Discover the theme in any deck

```js
function discoverTheme() {
  const themes = figma.getDocumentThemes();
  const pres = figma.currentPage.children[0];
  const fonts = new Set();
  pres.findAll(n => n.type === 'TEXT').forEach(t => {
    if (t.fontName !== figma.mixed) fonts.add(JSON.stringify(t.fontName));
    else t.getStyledTextSegments(['fontName']).forEach(s => fonts.add(JSON.stringify(s.fontName)));
  });
  return {
    themes: themes.map(t => ({ id: t.id, name: t.name })),
    fonts: [...fonts].map(f => JSON.parse(f)),
    textStyles: (figma.getLocalTextStyles() || []).map(s => ({
      id: s.id, name: s.name, font: s.fontName, size: s.fontSize
    })),
    colorVars: themes.flatMap(t => t.variableIds.map(id => {
      const v = figma.variables.getVariableById(id);
      return v ? { name: v.name, values: v.valuesByMode } : null;
    })).filter(Boolean)
  };
}
```

---

*Load this document as a domain skill whenever working with `figma.com/slides/`. All commands execute via `javascript_tool` targeting the Figma Slides tab.*

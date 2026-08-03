import "@testing-library/jest-dom/vitest";

// jsdom does not implement `scrollIntoView` — polyfill with a no-op so
// components like TranscriptDisplay (which call it on every update) don't
// throw in tests that render them for real instead of mocking them out.
// Individual test files may still override this with their own spy/mock.
if (!Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = () => {};
}

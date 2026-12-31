// Reproduction and permission to hyperlink are separate rights.
export function textOnlySource(url?: string | null) {
  if (!url) return false;
  try {
    return /(^|\.)mumbaiport\.gov\.in\.?$/i.test(new URL(url).hostname);
  } catch {
    return true;
  }
}

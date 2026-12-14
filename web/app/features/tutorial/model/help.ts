import { type Topic } from "./glossary";
import { identify, topic } from "./topics";

const margin = 12;
const gap = 6;
const limit = 90;
const controls = "button, summary, label, input, select, th, legend, h2, h3, h4, abbr";

function caption(element: HTMLElement): string {
    const label = element.closest("label") ?? element;
    return (
        element.getAttribute("aria-label") ??
        Array.from(label.childNodes)
            .filter((node) => node.nodeType === Node.TEXT_NODE)
            .map((node) => node.textContent)
            .join(" ")
            .trim()
    );
}

export function anchor(target: EventTarget | null): HTMLElement | null {
    if (!(target instanceof Element) || !target.closest("main")) {
        return null;
    }
    if (target.closest(".glossary, code, .masthead, .chapters, option, [role=tooltip]")) {
        return null;
    }
    return target.closest<HTMLElement>(controls);
}

export function lookup(element: HTMLElement): Topic | undefined {
    if (element instanceof HTMLButtonElement && element.matches(".hint, .read-term")) {
        return topic(element.value) ? element.value : undefined;
    }
    const text = caption(element);
    return text.length <= limit ? identify(text) : undefined;
}

export function position(element: HTMLElement, tip: HTMLElement): void {
    const box = element.getBoundingClientRect();
    const width = document.documentElement.clientWidth;
    const height = document.documentElement.clientHeight;
    const left = Math.min(box.left, width - tip.offsetWidth - margin);
    const below = box.bottom + gap;
    const above = box.top - tip.offsetHeight - gap;
    const top = below + tip.offsetHeight + margin <= height ? below : above;
    tip.style.left = `${String(Math.max(margin, left))}px`;
    tip.style.top = `${String(Math.max(margin, top))}px`;
}

export function describe(element: HTMLElement, id: string, action: "add" | "delete"): void {
    const key = "aria-describedby";
    const ids = new Set(element.getAttribute(key)?.split(/\s+/u));
    ids[action](id);
    if (ids.size) {
        element.setAttribute(key, [...ids].join(" "));
    } else {
        element.removeAttribute(key);
    }
}

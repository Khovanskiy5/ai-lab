import { onBeforeUnmount, onMounted } from "vue";

import { studio } from "./studio";

function cycle(): void {
    const panels = [...document.querySelectorAll<HTMLElement>(".pane")].filter(
        (panel) => panel.getClientRects().length,
    );
    if (!panels.length) {
        return;
    }
    const index = panels.findIndex((panel) => panel.contains(document.activeElement));
    panels[(index + 1) % panels.length]?.focus();
}
export function shortcuts(open: () => void): void {
    const { enabled, focused } = studio();
    function shortcut(event: KeyboardEvent): void {
        if (document.querySelector("dialog[open]")) {
            return;
        }
        if ((event.metaKey || event.ctrlKey) && event.code === "KeyK") {
            event.preventDefault();
            open();
        } else if (enabled.value && event.key === "F6") {
            event.preventDefault();
            cycle();
        } else if (event.key === "Escape") {
            focused.value = false;
        }
    }
    onMounted(() => {
        window.addEventListener("keydown", shortcut);
    });
    onBeforeUnmount(() => {
        window.removeEventListener("keydown", shortcut);
    });
}

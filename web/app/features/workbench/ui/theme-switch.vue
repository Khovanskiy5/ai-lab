<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from "vue";

const choices = {
    system: { name: "Как в системе", path: "M2 4H22V18H2Z M8 22H16 M12 18V22" },
    light: {
        name: "Светлая тема",
        path: "M12 2V4 M12 20V22 M2 12H4 M20 12H22 M5 5L6 6 M18 18L19 19 M5 19L6 18 M18 6L19 5",
    },
    dark: { name: "Тёмная тема", path: "M20 15A9 9 0 0 1 9 3A9.5 9.5 0 1 0 20 15Z" },
};
type Theme = keyof typeof choices;
const key = "trace.theme.v1";
const media = window.matchMedia("(prefers-color-scheme: dark)");
function load(): Theme {
    try {
        const theme = localStorage.getItem(key);
        return theme === "dark" || theme === "light" ? theme : "system";
    } catch {
        return "system";
    }
}
const choice = ref(load());
function apply(): void {
    const system = media.matches ? "dark" : "light";
    document.documentElement.setAttribute(
        "data-theme",
        choice.value === "system" ? system : choice.value,
    );
}
apply();
media.addEventListener("change", apply);
onBeforeUnmount(() => {
    media.removeEventListener("change", apply);
});
watch(choice, (theme) => {
    apply();
    try {
        localStorage.setItem(key, theme);
    } catch {
        // В приватном окне выбор действует до перезагрузки.
        return;
    }
});
</script>
<template>
    <fieldset aria-label="Оформление">
        <label v-for="(item, value) in choices" :key="value" :title="item.name">
            <input
                v-model="choice"
                type="radio"
                name="theme"
                :value="value"
                :aria-label="item.name"
            />
            <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
                <path :d="item.path" />
                <circle v-if="value === 'light'" cx="12" cy="12" r="4" />
            </svg>
        </label>
    </fieldset>
</template>
<style scoped>
fieldset {
    display: flex;
    gap: 2px;
    margin: 0;
    padding: 2px;
    border: 1px solid var(--color-terminal-field);
    border-radius: 2rem;
}
label {
    position: relative;
    display: grid;
    place-items: center;
    inline-size: 1.75rem;
    block-size: 1.75rem;
    color: var(--color-terminal-dim);
    border-radius: 50%;
}
label:has(:checked) {
    background: var(--color-terminal-field);
    color: var(--color-terminal-ink);
}
label:has(:focus-visible) {
    outline: 2px solid currentColor;
}
input {
    position: absolute;
    inset: 0;
    cursor: pointer;
    margin: 0;
    opacity: 0;
}
svg {
    fill: none;
    stroke: currentColor;
    stroke-width: 1.8;
    stroke-linecap: round;
    stroke-linejoin: round;
}
@media (forced-colors: active) {
    label:has(:checked) {
        outline: 1px solid;
    }
}
</style>

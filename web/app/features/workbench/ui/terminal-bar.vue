<script setup lang="ts">
import { computed } from "vue";

import { session } from "../../debugger/model/session";
import CommandMenu from "./command-menu.vue";
import ThemeSwitch from "./theme-switch.vue";

const { connected, model, busy, paused, lab_pending: pending } = session();
const state = computed(() => {
    if (!connected.value) {
        return "нет связи";
    }
    if (paused.value) {
        return "пауза";
    }
    return busy.value || pending.value ? "расчёт" : "готова";
});
</script>
<template>
    <header class="terminal">
        <a
            class="prompt"
            href="https://khovanskiy.ru/"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="khovanskiy.ru — сайт автора, откроется в новой вкладке"
        >
            <span aria-hidden="true">➜</span> khovanskiy<span>.ru</span
            ><span aria-hidden="true">:~</span>
            <span aria-hidden="true">$</span>
        </a>
        <CommandMenu />
        <span class="connection" :class="{ online: connected }" :title="model">
            <span class="model">{{ model }} ·</span> {{ state }}
        </span>
        <ThemeSwitch />
    </header>
</template>
<style scoped>
.terminal {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 0.3125rem 1rem;
    color: var(--color-terminal-ink);
    background: var(--color-terminal);
    font: 600 0.875rem/1.5 var(--font-mono);
}
.prompt {
    color: var(--color-terminal-ink);
    text-decoration: none;
    font-size: clamp(0.8125rem, 3.8vw, 1rem);
    white-space: nowrap;
}
.prompt:focus-visible {
    outline-color: var(--color-path);
}
@media (hover: hover) {
    .prompt:hover {
        text-decoration: underline;
    }
}
.prompt span:first-child,
.online::before {
    color: var(--color-online);
}
.prompt span:nth-child(2),
.model {
    color: var(--color-terminal-dim);
}
.prompt span:nth-child(3) {
    color: var(--color-path);
}
.prompt span:last-child {
    color: var(--color-prompt);
}
.connection {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    white-space: nowrap;
}
.connection::before {
    content: "";
    inline-size: 0.5rem;
    block-size: 0.5rem;
    background: var(--color-prompt);
    border-radius: 50%;
}
.online::before {
    background: currentColor;
}
@media (width <= 62rem) {
    .model {
        display: none;
    }
}
@media (width <= 40rem) {
    .terminal {
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 0.25rem 0.75rem;
        padding-inline: 0.75rem;
    }
    .terminal :deep(fieldset) {
        grid-area: 1/2;
        justify-self: end;
    }
    .connection {
        justify-self: end;
        font-size: 0.75rem;
    }
}
</style>

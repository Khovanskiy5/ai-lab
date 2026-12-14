<script setup lang="ts">
import { glossary, type Topic } from "../model/glossary";

defineProps<{
    /** Статья с пояснением для этого элемента. */
    name: Topic;
}>();
</script>
<template>
    <button
        class="hint"
        type="button"
        :value="name"
        :aria-label="`Что значит «${glossary[name][0]}»?`"
        aria-haspopup="dialog"
    >
        <span>?</span>
    </button>
</template>
<style scoped>
button.hint {
    display: inline-grid;
    place-items: center;
    vertical-align: middle;
    padding: 0;
    flex-shrink: 0;
    inline-size: 1.5rem;
    block-size: 1.5rem;
    margin-inline: 0.125rem;
    border: 0;
    background: transparent;
    border-radius: 50%;
    color: var(--color-muted);
}
.hint span {
    display: grid;
    place-items: center;
    inline-size: 1rem;
    block-size: 1rem;
    border: 1px solid currentColor;
    border-radius: 50%;
    font: 600 0.6875rem/1 var(--font-body);
    letter-spacing: normal;
}
button.hint:focus-visible {
    color: var(--color-action);
}
@media (hover: hover) {
    button.hint:hover,
    button.hint:focus-visible {
        color: var(--color-action);
        background: var(--color-wash);
    }
}
@media (pointer: coarse) {
    button.hint {
        inline-size: 2rem;
        block-size: 2rem;
    }
}
</style>

<script setup lang="ts">
import { computed } from "vue";

import type { Point } from "../model/projection";

const preview = defineModel<number | undefined>();
const { dots, cursor, captions, hasMoved } = defineProps<{
    /** Координаты этапов на экране. */
    dots: Point[];
    /** Закреплённый этап. */
    cursor: number;
    /** Подписи этапов. */
    captions: string[];
    /** Перетаскивание вместо щелчка. */
    hasMoved: boolean;
}>();
const emit = defineEmits<{ seek: [index: number] }>();
const points = computed(() => dots.map(({ x, y }) => [x, y].join(",")));
function choose(event: MouseEvent, index: number): void {
    if (!hasMoved || event.detail === 0) {
        emit("seek", index);
    }
}
function highlight(event: PointerEvent, index: number): void {
    if (!event.buttons && event.pointerType !== "touch") {
        preview.value = index;
    }
}
function leave(): void {
    preview.value = undefined;
}
function focus(event: FocusEvent, index: number): void {
    if (event.target instanceof Element && event.target.matches(":focus-visible")) {
        preview.value = index;
    }
}
function keyboard(event: KeyboardEvent, index: number): void {
    if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        emit("seek", index);
    }
}
</script>
<template>
    <svg viewBox="0 0 560 330">
        <polyline
            :points="points.join(' ')"
            fill="none"
            stroke="var(--color-muted)"
            stroke-dasharray="3 5"
        />
        <polyline
            :points="points.slice(0, cursor + 1).join(' ')"
            fill="none"
            stroke="var(--color-muted)"
            stroke-width="2"
        />
        <g v-for="(p, i) in dots" :key="i">
            <g
                v-if="i % 2 === 0"
                role="button"
                tabindex="0"
                :aria-label="captions[i]"
                :aria-pressed="cursor === i"
                @pointerenter="(event) => highlight(event, i)"
                @pointerleave="leave"
                @focus="(event) => focus(event, i)"
                @blur="leave"
                @click="(event) => choose(event, i)"
                @keydown="(event) => keyboard(event, i)"
            >
                <circle :cx="p.x" :cy="p.y" r="9" fill="transparent" />
                <circle
                    :cx="p.x"
                    :cy="p.y"
                    :r="cursor === i ? 4.5 : 3.5"
                    fill="var(--color-paper)"
                    stroke="var(--color-muted)"
                    stroke-width="1.25"
                    vector-effect="non-scaling-stroke"
                />
            </g>
        </g>
    </svg>
</template>
<style scoped>
svg {
    position: absolute;
    inset: 0;
    inline-size: 100%;
    pointer-events: none;
}
[role="button"] {
    pointer-events: auto;
    cursor: pointer;
    background: transparent;
}

[role="button"]:focus:not(:focus-visible) {
    outline: none;
}
[role="button"]:focus-visible {
    outline: 1px solid var(--color-action);
    outline-offset: 1px;
}
[aria-pressed="true"] circle:last-child {
    stroke: var(--color-action);
    fill: var(--color-wash);
}
[role="button"]:is(:focus-visible, :hover) circle:last-child {
    stroke: var(--color-action);
}

@media (forced-colors: active) {
    polyline {
        stroke: CanvasText;
    }
}
</style>

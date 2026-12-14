<script setup lang="ts">
import { computed, useId } from "vue";

import type { Space } from "../model/context";
import { caption } from "../model/numbers";
import { axes, type Camera, limit, tilt, trails } from "../model/spatial";

const view = defineModel<Camera>({ required: true });
const { space, step, hasAxes, visible } = defineProps<{
    /** Три координаты на каждый слой в обоих контекстах. */
    space: Space;
    /** Текущий слой или ноль для входа. */
    step: number;
    /** Отображать линейный базис PCA. */
    hasAxes: boolean;
    /** Видимый путь или оба сразу. */
    visible: string;
}>();
const direction = useId();
const scene = computed(() =>
    trails(space, step, view.value).filter((line) => visible === "both" || line.side === visible),
);
const basis = computed(() => axes(view.value));
let drag: { id: number; x: number; y: number; yaw: number; pitch: number } | undefined;
function start(event: PointerEvent): void {
    if (!event.isPrimary || !(event.currentTarget instanceof SVGSVGElement)) {
        return;
    }
    event.currentTarget.setPointerCapture(event.pointerId);
    drag = { id: event.pointerId, x: event.clientX, y: event.clientY, ...view.value };
}
function move(event: PointerEvent): void {
    if (drag?.id !== event.pointerId) {
        return;
    }
    const yaw = drag.yaw + event.clientX - drag.x;
    const pitch = drag.pitch + event.clientY - drag.y;
    view.value = {
        ...view.value,
        yaw: Math.max(-limit, Math.min(limit, yaw)),
        pitch: Math.max(-tilt, Math.min(tilt, pitch)),
    };
}
function release(): void {
    drag = undefined;
}
</script>
<template>
    <svg
        viewBox="0 0 600 420"
        role="img"
        aria-label="Два пути в пространстве. Поворот доступен ползунками."
        @pointerdown="start"
        @pointermove="move"
        @lostpointercapture="release"
    >
        <defs>
            <marker
                :id="direction"
                viewBox="0 0 10 10"
                refX="19"
                refY="5"
                markerWidth="5"
                markerHeight="5"
                orient="auto"
            >
                <path d="M 0 0 L 10 5 L 0 10 Z" fill="context-stroke" />
            </marker>
        </defs>
        <g v-if="hasAxes" transform="translate(54 54)">
            <g v-for="(axis, i) in basis" :key="i">
                <line class="cursor" :x2="axis.x" :y2="axis.y" />
                <text :x="axis.x * 1.4" :y="axis.y * 1.4" text-anchor="middle">
                    {{ i + 1 }}
                </text>
            </g>
        </g>
        <g v-for="line in scene" :key="line.side" :class="line.side">
            <polyline :class="line.side" class="line future" :points="line.future" />
            <polyline
                :class="line.side"
                class="line"
                :points="line.past"
                :marker-end="`url(#${direction})`"
            />
            <circle
                v-for="(point, i) in line.points"
                :key="i"
                class="dot"
                :class="{ future: i > step }"
                :cx="point.x"
                :cy="point.y"
                r="5"
            >
                <title>{{ line.side.toUpperCase() }} · {{ caption(i) }}</title>
            </circle>
        </g>
        <g v-for="line in scene" :key="`label-${line.side}`">
            <g
                v-if="line.current"
                :class="line.side"
                :transform="`translate(${line.current.x} ${line.current.y})`"
            >
                <circle class="dot" :r="line.side === 'a' ? 10 : 6" />
                <text
                    :x="line.side === 'a' ? -18 : 18"
                    :y="line.side === 'a' ? -12 : 18"
                    text-anchor="middle"
                >
                    {{ line.side.toUpperCase() }}
                </text>
            </g>
        </g>
    </svg>
</template>
<style scoped src="../styles/paths.css"></style>
<style scoped>
svg {
    touch-action: none;
    cursor: grab;
    background: var(--color-bg);
    border-radius: 0.75rem;
}
svg:active {
    cursor: grabbing;
}
.future {
    opacity: 0.35;
}
</style>

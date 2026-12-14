<script setup lang="ts">
import { computed, ref, useId } from "vue";

import { type Arrow, origin, type Vector3 } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";
import { projection } from "../model/projection";
import { rotation } from "../model/rotation";
import VectorControls from "./vector-controls.vue";
import VectorTrack from "./vector-track.vue";

const {
    arrows,
    track = [],
    cursor = 0,
    title,
    captions = [],
} = defineProps<{
    /** Подписи этапов с показаниями до проекции. */
    captions?: string[];
    /** Векторы текущего состояния. */
    arrows: Arrow[];
    /** Все этапы пути в общей системе координат. */
    track?: Vector3[];
    /** Последний пройденный этап. */
    cursor?: number;
    /** Описание сцены. */
    title: string;
}>();
const emit = defineEmits<{ seek: [index: number] }>();
const id = useId();
const { yaw, pitch, start, move, stop, reset, hasMoved } = rotation();
const hover = ref<number>();
const preview = computed(() => hover.value ?? cursor);
const styles = ["state", "attention", "mlp", "result"] as const;
const project = computed(() => projection(yaw.value, pitch.value, track, arrows));
const zero = computed(() => project.value(origin));
const dots = computed(() => track.map(project.value));
function seek(index: number): void {
    emit("seek", index);
}
const lines = computed(() =>
    arrows.map((arrow) => ({
        ...arrow,
        start: project.value(arrow.from),
        end: project.value(arrow.to),
    })),
);
</script>

<template>
    <div class="scene">
        <p class="gesture">
            Перетащите график мышью или пальцем, чтобы повернуть его.
            <span v-if="track.length">Наведите на точку для просмотра, нажмите для выбора.</span>
        </p>
        <div v-if="track.length" class="preview">
            <b>{{ preview === cursor ? "Выбрано" : "Просмотр" }}</b> · {{ captions[preview] }}
        </div>
        <div
            class="plot"
            role="group"
            :aria-label="title"
            @pointerdown="start"
            @pointermove="move"
            @pointerup="stop"
            @pointercancel="stop"
            @lostpointercapture="stop"
        >
            <svg viewBox="0 0 560 330">
                <g v-for="style in styles" :key="style">
                    <marker
                        :id="`${id}-${style}`"
                        viewBox="0 0 10 10"
                        refX="9"
                        refY="5"
                        markerWidth="10"
                        markerHeight="10"
                        markerUnits="userSpaceOnUse"
                        orient="auto-start-reverse"
                    >
                        <path :class="style" d="M0 0L10 5L0 10L2.5 5Z" fill="currentColor" />
                    </marker>
                </g>
                <g stroke="var(--color-edge)">
                    <line x1="10" x2="550" :y1="zero.y" :y2="zero.y" />
                    <line :x1="zero.x" :x2="zero.x" y1="10" y2="320" />
                </g>
                <g
                    v-for="line in lines"
                    :key="line.label"
                    :class="[line.style, { overlay: track.length }]"
                >
                    <title>
                        {{ line.label }}: {{ line.from.map(decimal).join(" / ") }} →
                        {{ line.to.map(decimal).join(" / ") }}
                    </title>
                    <line
                        :x1="line.start.x"
                        :x2="line.end.x"
                        :y1="line.start.y"
                        :y2="line.end.y"
                        stroke="currentColor"
                        :stroke-width="line.style === 'result' ? 1.5 : 2"
                        vector-effect="non-scaling-stroke"
                        :marker-end="`url(#${id}-${line.style})`"
                    />
                </g>
                <circle class="overlay" :cx="zero.x" :cy="zero.y" r="4" fill="var(--color-ink)" />
                <text
                    class="overlay"
                    :x="zero.x + 6"
                    :y="zero.y - 9"
                    fill="var(--color-ink)"
                    font-size="14"
                >
                    0
                </text>
            </svg>
            <VectorTrack
                v-if="track.length"
                v-model="hover"
                :dots="dots"
                :cursor="cursor"
                :captions="captions"
                :has-moved="hasMoved"
                @seek="seek"
            />
        </div>
        <VectorControls
            v-model:yaw="yaw"
            v-model:pitch="pitch"
            :arrows="arrows"
            @reset-view="reset"
        />
    </div>
</template>

<style scoped>
.scene {
    --color-attention: light-dark(rgb(217 113 23), rgb(231 127 23));
    --color-mlp: light-dark(rgb(0 156 128), rgb(0 168 136));
    min-inline-size: 0;
}

.gesture {
    margin: 0 0 0.5rem;
}
.preview {
    padding: 0.5rem 0.75rem;
    background: var(--color-wash);
    font-size: 0.875rem;
    min-block-size: 3.75rem;
}
.overlay {
    pointer-events: none;
}
svg {
    display: block;
    inline-size: 100%;
}
.plot {
    position: relative;
    background: var(--color-bg);
    border-radius: 0.75rem;
    cursor: grab;
    touch-action: none;
    user-select: none;
}

.plot:active {
    cursor: grabbing;
}

.state {
    color: var(--color-bar);
}

.attention {
    color: var(--color-attention);
    stroke-dasharray: 6 3;
}

.mlp {
    color: var(--color-mlp);
    stroke-dasharray: 2 3;
}

.result {
    color: var(--color-ink);
}

@media (forced-colors: active) {
    line {
        stroke: CanvasText;
    }

    text,
    path {
        fill: CanvasText;
    }
}
</style>

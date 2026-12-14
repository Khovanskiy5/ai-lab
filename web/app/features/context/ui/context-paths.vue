<script setup lang="ts">
import { computed } from "vue";

import { percent } from "../../../contracts/trace";
import type { Paths } from "../model/context";
import { caption, fixed } from "../model/numbers";
import { layer, locate, nearest, project, sides } from "../model/projection";
import PathCoordinates from "./path-coordinates.vue";
import SpatialPaths from "./spatial-paths.vue";

const step = defineModel<number>({ required: true });
const { paths } = defineProps<{
    /** Состояния токена на входе и после каждого блока. */ paths: Paths;
}>();
const current = computed(() => paths.steps[step.value]);
const chart = computed(() => project(paths.steps));
const cursor = computed(() => chart.value.points[step.value]);
const selected = computed(() => chart.value.lines[step.value]);
function follow(event: PointerEvent): void {
    const point = locate(event);
    if (point !== undefined) {
        step.value = nearest(point, chart.value.lines);
    }
}
function track(event: PointerEvent): void {
    const point = locate(event);
    if (point !== undefined) {
        step.value = layer(point.x, paths.steps.length - 1);
    }
}
</script>

<template>
    <section>
        <h3>Последний токен {{ paths.tokens_a.at(-1) }} · ID {{ paths.token_id }}</h3>
        <SpatialPaths v-model="step" :paths="paths" />
        <PathCoordinates :paths="paths" />
        <h3>Сравнение в плоскости и углы</h3>
        <p>
            Оба пути показаны на одних осях. Это первые две главные компоненты (PCA) векторов
            единичной длины. Они сохраняют {{ percent(paths.fraction) }} разброса и не имеют
            заданного смысла. Углы измерены до проекции в {{ paths.width }} координатах.
        </p>
        <div class="row">
            <label class="row grow"
                >{{ caption(step) }}
                <input
                    v-model.number="step"
                    type="range"
                    min="0"
                    :max="paths.steps.length - 1"
                    aria-label="Слой на обоих путях"
                />
            </label>
            <span class="row key a">A</span>
            <span class="row key b">B</span>
        </div>
        <div v-if="selected && cursor && current" class="columns charts">
            <svg
                viewBox="0 0 440 308"
                role="img"
                aria-label="Пути A и B. Слой выбирается ползунком или наведением."
                @pointermove="follow"
                @pointerdown="follow"
            >
                <path
                    class="axis"
                    :d="`M 12 ${chart.origin.y} H 428 M ${chart.origin.x} 12 V 296`"
                />
                <text x="428" :y="chart.origin.y - 7" text-anchor="end">1</text>
                <text :x="chart.origin.x + 7" y="18">2</text>
                <polyline
                    v-for="side in sides"
                    :key="side"
                    class="line"
                    :class="side"
                    :points="chart.route(side)"
                />
                <g v-for="side in sides" :key="side" :class="side">
                    <circle class="dot" :cx="selected[side].x" :cy="selected[side].y" r="6" />
                    <text
                        :x="selected[side].x + (side === 'a' ? -13 : 13)"
                        :y="selected[side].y + (side === 'a' ? -8 : 17)"
                        text-anchor="middle"
                    >
                        {{ side.toUpperCase() }}
                    </text>
                </g>
            </svg>
            <div>
                <h3>Угол между A и B по слоям</h3>
                <svg
                    viewBox="0 0 440 145"
                    role="img"
                    aria-label="Угол от входа до последнего блока"
                    @pointermove="track"
                    @pointerdown="track"
                >
                    <path d="M 18 22 H 422 M 18 112 H 422" class="axis" />
                    <text x="18" y="16">{{ fixed(chart.peak) }}°</text>
                    <text x="18" y="135">Вход · 0° на оси</text>
                    <text x="422" y="135" text-anchor="end">Слой {{ paths.steps.length - 1 }}</text>
                    <line class="cursor" :x1="cursor.x" :x2="cursor.x" y1="22" y2="112" />
                    <polyline class="line a" :points="chart.angles" />
                    <circle class="dot a" :cx="cursor.x" :cy="cursor.y" r="6" />
                </svg>
                <div class="readout" role="status">
                    <strong>{{ caption(step) }} · {{ fixed(current.angle) }}°</strong> между
                    состояниями
                    <div v-for="side in sides" :key="side" class="row key" :class="side">
                        {{ side.toUpperCase() }} · ({{ current[side].map(fixed).join("; ") }}) ·
                        длина
                        {{ fixed(side === "a" ? current.length_a : current.length_b) }}
                    </div>
                </div>
            </div>
        </div>
        <p>
            Близость на плоскости не доказывает сходства значений. Длины показаны для исходных
            векторов. Если длины фраз различаются, меняется и позиция последнего токена.
        </p>
    </section>
</template>

<style scoped src="../styles/columns.css"></style>

<style scoped src="../styles/readout.css"></style>

<style scoped src="../styles/paths.css"></style>

<style scoped src="../styles/range.css"></style>

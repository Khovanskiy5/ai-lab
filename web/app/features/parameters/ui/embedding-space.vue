<script setup lang="ts">
import { computed, ref } from "vue";

import { decimal, type LabData } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import TokenChoice from "./token-choice.vue";

const { data } = defineProps<{
    /** Проекция начальных векторов и сходство до проекции. */
    data: LabData["space"];
}>();
const initial = { angle: 25, tilt: 12 };
const angle = ref(initial.angle);
const tilt = ref(initial.tilt);
const chosen = ref(0);
const other = ref(1);
const degrees = 180;
const minimum = 1e-10;
const view = { x: 210, y: 190, width: 172, height: 162, radius: 9, depth: 3 };
const dots = computed(() => {
    const a = (angle.value * Math.PI) / degrees,
        b = (tilt.value * Math.PI) / degrees;
    const radius = Math.max(minimum, ...data.points.map((p) => Math.hypot(...p)));
    return data.points
        .map(([x, y, z], i) => {
            const side = (x * Math.cos(a) - z * Math.sin(a)) / radius;
            const depth = (z * Math.cos(a) + x * Math.sin(a)) / radius;
            const up = (y / radius) * Math.cos(b) - depth * Math.sin(b);
            const distance = (y / radius) * Math.sin(b) + depth * Math.cos(b);
            return {
                i,
                coordinates: [x, y, z].map(decimal).join(" / "),
                x: view.x + view.width * side,
                y: view.y - view.height * up,
                r: view.radius + view.depth * distance,
            };
        })
        .sort((a, b) => a.r - b.r);
});
const pair = computed(() => data.similarities[chosen.value]?.[other.value]);
function keyboard(event: KeyboardEvent, index: number): void {
    if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        chosen.value = index;
    }
}
</script>

<template>
    <p>
        Одна точка — один уникальный токен до учёта контекста. Вместо 896 чисел оставлены три оси
        PCA. Они сохраняют {{ percent(data.fraction) }} разброса этой выборки, а не «процент
        смысла». Вращайте проекцию, чтобы заметить наложения.
    </p>
    <div class="cloud">
        <svg
            viewBox="0 0 420 380"
            aria-label="Вращаемая проекция векторов токенов, номера соответствуют таблице"
        >
            <line x1="20" x2="400" y1="190" y2="190" stroke="var(--color-edge)" />
            <line x1="210" x2="210" y1="15" y2="365" stroke="var(--color-edge)" />
            <g
                v-for="p in dots"
                :key="p.i"
                tabindex="0"
                role="button"
                :aria-label="`Выбрать ${p.i + 1} · ${data.tokens[p.i]}`"
                :transform="`translate(${p.x},${p.y})`"
                :aria-pressed="chosen === p.i"
                @click="() => (chosen = p.i)"
                @keydown="(event) => keyboard(event, p.i)"
            >
                <title>
                    {{ p.i + 1 }} · {{ data.tokens[p.i] }} ·
                    {{ p.coordinates }}
                </title>
                <circle :r="p.r + 4" fill="var(--color-paper)" />
                <circle
                    :r="p.r + 2"
                    :stroke="p.i === chosen ? 'var(--color-action)' : 'var(--color-bar)'"
                    :stroke-width="p.i === chosen ? 4 : 1.5"
                    :fill="p.i === chosen ? 'var(--color-wash)' : 'var(--color-paper)'"
                />
                <text y="4" font-size="11" text-anchor="middle" fill="var(--color-ink)">
                    {{ p.i + 1 }}
                </text>
            </g>
        </svg>
        <div>
            <label>Поворот <input v-model.number="angle" type="range" min="-180" max="180" /></label
            ><label>Наклон <input v-model.number="tilt" type="range" min="-90" max="90" /></label>
            <TokenChoice v-model="chosen" title="Точка" :tokens="data.tokens" />
            <TokenChoice v-model="other" title="Сравнить с" :tokens="data.tokens" />
            <p>
                Косинусное сходство исходных векторов:
                <b>{{ pair === undefined ? "—" : decimal(pair) }}</b
                >. Чем ближе к 1, тем ближе их направления. Это не вероятность и не гарантия
                сходства значений слов.
            </p>
            <details>
                <summary>Координаты всех точек</summary>
                <p v-for="(point, i) in data.points" :key="i">
                    {{ i + 1 }} · {{ data.tokens[i] }}: {{ point.map(decimal).join(" / ") }}
                </p>
            </details>
        </div>
    </div>
</template>

<style scoped>
.cloud {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
    align-items: center;
    gap: 0.9375rem;
}

.cloud svg {
    inline-size: 100%;
    max-block-size: 24.375rem;
    background: var(--color-bg);
    border-radius: 0.875rem;
}

.cloud g {
    cursor: pointer;
}

.cloud g:hover circle:last-of-type,
.cloud g:focus circle:last-of-type {
    stroke: var(--color-ink);
}

label {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-block-end: 0.625rem;
}

select {
    max-inline-size: 60%;
}

@media (max-width: 42.5rem) {
    .cloud {
        grid-template-columns: minmax(0, 1fr);
    }
}
</style>

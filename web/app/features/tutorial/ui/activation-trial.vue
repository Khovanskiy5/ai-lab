<script setup lang="ts">
import { ref } from "vue";

import { curves } from "../model/playground";

const input = ref(-1);
const scale = 15;
const bound = 4;
const count = 80;
const graphs = curves.map((curve) => {
    const points = Array.from({ length: count + 1 }, (_, index) => {
        const x = bound * ((2 * index) / count - 1);
        return [x * scale, -curve.evaluate(x) * scale].join(",");
    });
    return { ...curve, points: points.join(" ") };
});
function format(value: number): string {
    return value.toLocaleString("ru-RU", { maximumFractionDigits: 5 });
}
</script>
<template>
    <h3>Четыре функции, одно входное число</h3>
    <p>
        Подвигайте ползунок. По горизонтали — вход, по вертикали — выход. Масштаб одинаковый от −4
        до 4. Точка отмечает результат для вашего числа.
    </p>
    <div class="row">
        <label
            >Вход x = {{ format(input) }}
            <input v-model.number="input" type="range" min="-4" max="4" step="0.05"
        /></label>
        <button v-for="x in [-2, 0, 2]" :key="x" type="button" @click="() => (input = x)">
            {{ x }}
        </button>
    </div>
    <div class="graphs">
        <div v-for="curve in graphs" :key="curve.name">
            <b>{{ curve.name }} → {{ format(curve.evaluate(input)) }}</b>
            <svg viewBox="-80 -70 160 140" aria-hidden="true">
                <path d="M-61 0H61 M0 -61V61" stroke="var(--color-muted)" />
                <text x="-78" y="4">−4</text>
                <text x="65" y="4">4</text>
                <text x="4" y="-56">4</text>
                <text x="4" y="64">−4</text>
                <polyline
                    :points="curve.points"
                    stroke="var(--color-action)"
                    fill="none"
                    stroke-width="2"
                />
                <circle
                    :cx="input * scale"
                    :cy="-curve.evaluate(input) * scale"
                    r="4"
                    fill="currentColor"
                    stroke="var(--color-paper)"
                />
            </svg>
            <code>{{ curve.formula }}</code>
            <p>{{ curve.explanation }}</p>
        </div>
    </div>
    <p>
        Попробуйте −2 и +2. Какие функции пропускают небольшое отрицательное значение? Какая
        ограничивает выход и справа, и слева? В формулах e ≈ 2,718.
    </p>
</template>
<style scoped>
.graphs {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr));
    gap: 1rem;
    margin-block-start: 1rem;
}
svg {
    display: block;
    inline-size: 100%;
    max-block-size: 12rem;
    fill: currentColor;
    font-size: 0.625rem;
}
code {
    font-size: 0.8125rem;
}
label {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    color: var(--color-ink);
}
input {
    inline-size: min(18rem, 100%);
}
</style>

<script setup lang="ts">
import { computed, ref } from "vue";

import { type Arithmetic, degrees } from "../../../contracts/geometry";
import { decimal } from "../../../contracts/lab";
import { at, sum } from "../model/vectors";
import NearestTokens from "./nearest-tokens.vue";
import VectorScene from "./vector-scene.vue";

const { math } = defineProps<{
    /** Сумма и её соседи в словаре. */
    math: Arithmetic;
}>();
const separate = ref(false);
const arrows = computed(() => sum(math.points, separate.value ? "separate" : "sum"));
const expression = computed(() => {
    const [first, second, third] = math.parts.map((part) => part.text.trim());
    return [first, "−", second, "+", third].join(" ");
});
function between(first: number, second: number): string {
    return degrees(at(at(math.angles, first), second));
}
function toggle(): void {
    separate.value = !separate.value;
}
</script>

<template>
    <section>
        <div class="row between">
            <h3>{{ expression }}</h3>
            <button type="button" :aria-pressed="separate" @click="toggle">
                {{ separate ? "Показать сложение" : "Из общего начала" }}
            </button>
        </div>
        <div class="grid">
            <VectorScene :arrows="arrows" title="Вычитание и сложение трёх векторов" />
            <NearestTokens :math="math" />
        </div>
        <p>
            Длина суммы: {{ decimal(math.length) }}. Углы: A и B — {{ between(0, 1) }}; A и C —
            {{ between(0, 2) }}; B и C — {{ between(1, 2) }}.
        </p>
        <p v-for="(part, i) in math.parts" :key="i">
            {{ ["A", "B", "C"][i] }} · {{ part.text }} → {{ part.tokens.join(" · ") }} · длина
            {{ decimal(at(math.lengths, i)) }}
        </p>
        <p>
            Если слово состоит из нескольких токенов, берём среднее их векторов. Это приближение.
            Сравнение идёт с отдельными токенами словаря, без специальных токенов. Косинус не
            является вероятностью.
        </p>
    </section>
</template>

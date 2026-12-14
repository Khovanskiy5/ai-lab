<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";

const { input } = defineProps<{
    /** Первый вход из опыта с одним весом. */
    input: number;
}>();
const last = 3;
const values = [
    [2, -1],
    [1, last],
] as const;
const final = 3;
const delay = 1050;
const index = ref(0);
const step = ref(0);
const playing = ref(false);
const factors = computed(() => [input, 2] as const);
const row = computed(() => values[index.value] ?? values[0]);
const products = computed(
    () => [row.value[0] * factors.value[0], row.value[1] * factors.value[1]] as const,
);
let timer: ReturnType<typeof setInterval> | undefined;
function pause(): void {
    clearInterval(timer);
    timer = undefined;
    playing.value = false;
}
function play(): void {
    if (playing.value) {
        pause();
        return;
    }
    if (step.value === final) {
        step.value = 0;
    }
    playing.value = true;
    timer = setInterval(() => {
        step.value += 1;
        if (step.value === final) {
            pause();
        }
    }, delay);
}
function pick(i: number): void {
    pause();
    index.value = i;
    step.value = 0;
}
onBeforeUnmount(pause);
function advance(): void {
    step.value = (step.value + 1) % (final + 1);
}
</script>

<template>
    <details>
        <summary>Как несколько весов образуют матрицу? Покажите по шагам</summary>
        <p>
            Два входа [{{ input }}, 2] и две строки по два веса. Всего четыре параметра. Нажмите
            строку и проследите, откуда берётся её выход. Первое входное число связано с ползунком
            выше.
        </p>
        <div class="row">
            <button
                v-for="(line, i) in values"
                :key="i"
                type="button"
                :aria-pressed="index === i"
                @click="() => pick(i)"
            >
                Строка {{ i + 1 }} · [{{ line.join(", ") }}]
            </button>
        </div>
        <div class="stages">
            <div v-for="(w, i) in row" :key="i" class="stage" :class="{ lit: step === i + 1 }">
                <small>Вход {{ i + 1 }} × вес</small
                ><strong>{{ factors[i] }} × {{ w }} = {{ step > i ? products[i] : "?" }}</strong>
            </div>
            <div class="stage" :class="{ lit: step === final }">
                <small>Сумма → выход {{ index + 1 }}</small
                ><strong>{{ step === final ? products[0] + products[1] : "?" }}</strong>
            </div>
        </div>
        <div class="row">
            <button type="button" @click="play">
                {{ playing ? "Пауза" : "▶ Показать умножение" }}</button
            ><button type="button" :disabled="playing" @click="advance">
                {{ step === final ? "Сбросить" : "Следующий шаг" }}
            </button>
        </div>
        <p>
            В настоящей выходной матрице MLP у Qwen одна строка содержит 4 864 веса, а строк 896.
            Вместо четырёх чисел там 4 358 144. Смещения в этой матрице нет.
        </p>
    </details>
</template>

<style scoped>
.lit {
    background: var(--color-wash);
}

summary {
    font-size: 1rem;
}
</style>

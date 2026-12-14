<script setup lang="ts">
import { computed, ref } from "vue";

import { percent } from "../../../contracts/trace";
import TermHint from "../../tutorial/ui/term-hint.vue";

const words = ["снег", "стол", "лето"];
const scores = ref(words.map(() => 0));
const steps = ref(0);
const options = computed(() => {
    const values = scores.value.map((score) => Math.exp(score));
    const sum = values.reduce((a, b) => a + b, 0);
    return values.map((value, index) => {
        const probability = value / sum;
        return {
            name: words[index],
            score: scores.value[index] ?? 0,
            probability,
            gradient: probability - Number(index === 0),
        };
    });
});
const loss = computed(() => -Math.log(options.value[0]?.probability ?? 0));
function train(): void {
    scores.value = options.value.map(({ score, gradient }) => score - gradient / 2);
    steps.value++;
}
function reset(): void {
    scores.value = words.map(() => 0);
    steps.value = 0;
}
</script>

<template>
    <h2>Как учится модель <TermHint name="trainingstep" /></h2>
    <p>
        Это отдельный учебный пример, не Qwen. Модель из трёх чисел видит всегда одну фразу: «Зимой
        с неба падает …». Мы указываем, что в учебном тексте дальше было «снег».
    </p>
    <div class="stages">
        <div v-for="item in options" :key="item.name" class="stage">
            <b>{{ item.name }}</b>
            <strong>{{ percent(item.probability) }}</strong>
            <small
                >Параметр: {{ item.score.toFixed(3) }} · градиент:
                {{ item.gradient.toFixed(3) }}</small
            >
        </div>
    </div>
    <p>
        Шагов: {{ steps }}. Ошибка = −ln(вероятность «снег») = <b>{{ loss.toFixed(4) }}</b
        >. Как изменится ошибка, если вероятность правильного ответа вырастет?
    </p>
    <div class="row">
        <button type="button" class="primary" @click="train">Обучить на один шаг</button
        ><button type="button" @click="reset">Сбросить пример</button>
    </div>
    <p v-if="steps">
        Ошибка уменьшилась: мы вычли из каждого параметра половину его градиента. Нормализация
        softmax пересчитала вероятности. Это запоминание одного примера, не проверка знаний о зиме.
    </p>
    <p>
        Обучение меняет параметры. Генерация читает их. Вмешательство в отладчике меняет только
        промежуточные числа выбранного запуска, не веса Qwen.
    </p>
</template>

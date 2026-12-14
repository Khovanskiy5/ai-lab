<script setup lang="ts">
import { computed } from "vue";

import { decimal } from "../../../contracts/lab";
import { type Gradient, type Measure, measures, type Trial } from "../model/attribution";
import { contributions, histogram } from "../model/bars";
import ContributionTable from "./contribution-table.vue";
import GradientCoordinates from "./gradient-coordinates.vue";

const measure = defineModel<Measure>({ required: true });
const { result } = defineProps<{
    /** Распределение активаций или вклад токенов. */ result: Gradient | Trial;
}>();
const trial = computed(() => (result.operation === "gradient" ? undefined : result));
const gradient = computed(() => (result.operation === "gradient" ? result : undefined));
const signed = computed(() => gradient.value !== undefined && measure.value !== "norm");
const bars = computed(() =>
    result.operation === "gradient"
        ? contributions(result, measure.value)
        : histogram(result.distribution),
);
</script>

<template>
    <section>
        <h3>{{ trial ? "Распределение активаций по позициям" : "Вклад входных токенов" }}</h3>
        <p v-if="trial">
            Позиций: {{ trial.distribution.values.length }} · среднее
            {{ decimal(trial.distribution.mean) }} · стандартное отклонение
            {{ decimal(trial.distribution.std) }}. Правая граница включена только в последний
            интервал.
        </p>
        <template v-if="gradient">
            <div class="row measures">
                <button
                    v-for="(name, key) in measures"
                    :key="key"
                    type="button"
                    :aria-pressed="measure === key"
                    :disabled="key === 'integrated' && !gradient.integrated"
                    @click="() => (measure = key)"
                >
                    {{ name }}
                </button>
            </div>
            <p v-if="measure === 'norm'">
                Длина вектора производных логита по координатам эмбеддинга. Знака у длины нет.
            </p>
            <p v-else-if="measure === 'product'">
                Скалярное произведение градиента и эмбеддинга. Плюс — при небольшом усилении
                входного вектора логит растёт, минус — падает.
            </p>
            <p v-else-if="measure === 'effects'">
                Заменяем по одному входному вектору на
                {{ gradient.baseline === "space" ? "вектор пробела" : "ноль" }}. Число справа —
                исходный логит минус логит после замены. Плюс означает, что замена ослабила ответ.
                Эти эффекты не обязаны складываться: токены взаимодействуют.
            </p>
            <p v-else>
                Средний градиент по пути умножен на изменение входа и суммирован по координатам
                каждого токена.
            </p>
            <small v-if="signed"
                >От нуля влево — отрицательные значения, вправо — положительные.</small
            >
        </template>
        <ContributionTable
            :bars="bars"
            :measure="measure"
            :trial="trial !== undefined"
            :signed="signed"
        />
        <GradientCoordinates v-if="gradient" :gradient="gradient" />
    </section>
</template>

<style scoped>
.measures {
    margin-top: 14px;
}
</style>

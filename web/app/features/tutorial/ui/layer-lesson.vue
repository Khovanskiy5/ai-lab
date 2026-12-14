<script setup lang="ts">
import { computed } from "vue";

import { type Pass, percent } from "../../../contracts/trace";
import TermHint from "./term-hint.vue";

const { pass, chosen } = defineProps<{
    /** Доступные результаты одного прохода. */
    pass: Pass | undefined;
    /** Текущий шаг учебника. */
    step: number;
    /** Номер исследуемого слоя. */
    chosen: number;
    /** Количество голов внимания. */
    heads: number;
}>();
const emit = defineEmits<{ open: [layer: number] }>();
const layer = computed(() => pass?.layers[chosen - 1]);
const weights = computed(() => layer.value?.attention?.[0] ?? []);
const highest = computed(() => weights.value.indexOf(Math.max(...weights.value)));
function inspect(): void {
    emit("open", chosen);
}
</script>
<template>
    <template v-if="step === 2">
        <h3>Как модель учитывает начало фразы? <TermHint name="attention" /></h3>
        <p>
            Модель сравнивает последний фрагмент с ним самим и со всеми предыдущими. Для каждого она
            вычисляет долю, с которой его данные попадут в общую смесь. Это и есть внимание.
            Несколько таких расчётов идут параллельно. Каждый называют головой внимания.
        </p>
        <p v-if="highest >= 0 && pass">
            На слое {{ chosen }} в голове 1 из {{ heads }} самый большой вес у позиции
            {{ highest + 1 }} <code>{{ pass.tokens[highest] }}</code
            >: <b>{{ percent(weights[highest]!) }}</b
            >. Это не вероятность следующего слова и не доказательство важности.
        </p>
        <button v-if="layer?.attention" type="button" @click="inspect">
            Разобрать запрос, ключи и значения
        </button>
        <TermHint name="qkv" />
    </template>
    <template v-else-if="step === 3">
        <h3>Зачем прибавлять, а не заменять? <TermHint name="skip" /></h3>
        <p>
            К исходному вектору прибавляется результат внимания. Небольшая нейросеть MLP
            обрабатывает каждую позицию отдельно и добавляет ещё одну поправку. Получается запись
            для следующего слоя. Этот путь с прибавлением называют остаточной связью.
            <TermHint name="mlp" />
        </p>
        <div v-if="layer?.end && !layer.bypass" class="row">
            <span>Место итогового токена:</span><b>{{ layer.before.rank ?? "…" }}</b> → после
            внимания <b>{{ layer.middle?.rank ?? "…" }}</b> → на выходе
            <b>{{ layer.end.rank ?? "…" }}</b>
        </div>
        <button v-if="layer" type="button" @click="inspect">
            Проверить сложение по координатам
        </button>
    </template>
    <p v-if="layer?.bypass && (step === 2 || step === 3)">
        Слой {{ chosen }} отключён: его выход заменён входом. Выберите другой слой.
    </p>
</template>

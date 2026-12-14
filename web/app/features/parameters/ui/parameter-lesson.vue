<script setup lang="ts">
import { computed, ref } from "vue";

import type { Inventory } from "../../../contracts/lab";
import TermHint from "../../tutorial/ui/term-hint.vue";
import MatrixLesson from "./matrix-lesson.vue";
import ParameterInventory from "./parameter-inventory.vue";

defineProps<{
    /** Число параметров по частям модели. */
    inventory: Inventory | undefined;
}>();
const initial = 3;
const input = ref(initial);
const multiplier = 2;
const weight = ref(multiplier);
const bias = ref(0);
const result = computed(() => input.value * weight.value + bias.value);
function reset(): void {
    input.value = initial;
    weight.value = multiplier;
    bias.value = 0;
}
const explanation = computed(() => {
    if (input.value === 0) {
        return "При нулевом входе любой вес даёт нулевой вклад. Меняйте вес и убедитесь.";
    }
    if (weight.value === 0) {
        return "Вес равен нулю: меняйте вход, результат останется равен смещению.";
    }
    return [
        `При +1 ко входу результат изменится на ${String(weight.value)}.`,
        `При +1 к весу с прежним входом — на ${String(input.value)}.`,
    ].join(" ");
});
function zero(): void {
    weight.value = 0;
}
function reverse(): void {
    weight.value = weight.value === 0 ? -multiplier : -weight.value;
}
function clear(): void {
    input.value = 0;
}
</script>

<template>
    <h2>Что такое один параметр? <TermHint name="weight" /></h2>
    <p>
        Параметр — число, которое модель хранит после обучения. Вес говорит, на что умножить вход.
        Смещение — сколько прибавить. Подвигайте ползунки: результат меняется сразу.
    </p>
    <div class="equation">
        <label
            >Вход <strong>{{ input }}</strong
            ><input v-model.number="input" type="range" min="-5" max="5" /><small
                >Зависит от примера</small
            ></label
        ><b>×</b>
        <label
            >Вес <strong>{{ weight }}</strong
            ><input v-model.number="weight" type="range" min="-4" max="4" step="0.5" /><small
                >Параметр № 1</small
            ></label
        ><b>+</b>
        <label
            >Смещение <strong>{{ bias }}</strong
            ><input v-model.number="bias" type="range" min="-5" max="5" /><small
                >Параметр № 2</small
            ></label
        ><b>=</b>
        <div aria-live="polite">
            Выход <strong>{{ result }}</strong
            ><small>Результат расчёта</small>
        </div>
    </div>
    <div class="row">
        <button type="button" @click="zero">Обнулить вес</button
        ><button type="button" @click="reverse">Поменять знак</button
        ><button type="button" @click="clear">Убрать вход</button
        ><button type="button" @click="reset">Сначала</button>
    </div>
    <p class="compare">{{ explanation }} Это ещё не вероятность слова.</p>
    <details>
        <summary>Чем вес отличается от нейрона, активации и настройки?</summary>
        <p>
            <b>Нейрон</b> получает несколько чисел. Он умножает каждое на свой вес и складывает
            результаты. В зависимости от архитектуры добавляется смещение и применяется нелинейная
            функция. У одного нейрона может быть много параметров.
        </p>
        <p>
            <b>Активация</b> — промежуточный результат для конкретного входа. Одно и то же число в
            таблице весов работает для разных фраз, но умножается на разные активации.
        </p>
        <p>
            <b>Настройка запуска</b>, например число новых токенов, задаётся пользователем. Это не
            обученный параметр. А 0,5B в имени модели — округлённое число параметров в миллиардах,
            не объём памяти и не число фактов.
        </p>
    </details>
    <MatrixLesson :input="input" />
    <ParameterInventory v-if="inventory" :inventory="inventory" />
</template>

<style scoped>
.equation {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr) auto) minmax(0, 1fr);
    gap: 0.75rem;
    align-items: center;
    margin: 1.25rem 0;
}

.equation > label,
.equation > div {
    display: grid;
    gap: 0.25rem;
    padding: 0.875rem;
    background: var(--color-bg);
    border-radius: 0.75rem;
    min-inline-size: 0;
}

.equation > div {
    background: var(--color-wash);
}

.equation strong {
    font-size: 1.875rem;
    color: var(--color-ink);
}

.equation input {
    inline-size: 100%;
    margin: 0;
    accent-color: var(--color-action);
}

.equation > b {
    font-size: 1.4375rem;
}

summary {
    font-size: 1rem;
}

@media (max-width: 46.875rem) {
    .equation {
        display: flex;
        flex-direction: column;
        gap: 0;
    }

    .equation > label,
    .equation > div {
        inline-size: 100%;
        display: grid;
        grid-template-columns: minmax(0, 1fr) auto;
        align-items: center;
        padding: 0.375rem 0.75rem;
    }

    .equation strong {
        font-size: 1.25rem;
    }

    .equation small {
        grid-column: 1/-1;
    }

    .equation input {
        grid-column: 1/-1;
    }
}
</style>

<script setup lang="ts">
import type { TrainingOptions } from "../../../../contracts/lab";
import { defaults } from "../../model/comparison";
import { loss as fmt } from "../../model/numbers";

const options = defineModel<TrainingOptions>({ required: true });
defineProps<{
    /** Доступен новый расчёт. */
    ready: boolean;
    /** Идёт обучение. */
    pending: boolean;
}>();
const emit = defineEmits<{ calculate: [] }>();
function calculate(): void {
    emit("calculate");
}
function reset(): void {
    options.value = { ...defaults };
}
</script>

<template>
    <form @submit.prevent="calculate">
        <fieldset :disabled="pending" class="row controls">
            <label
                >Шагов ожидания<input
                    v-model.number="options.patience"
                    type="number"
                    min="1"
                    max="15"
                    required
            /></label>
            <label
                >Dropout, %<input
                    v-model.number="options.dropout"
                    type="number"
                    min="1"
                    max="60"
                    required
            /></label>
            <label
                >Убывание весов<select v-model="options.decay">
                    <option v-for="n in [1, 5, 10, 30, 50, 100]" :key="n" :value="n">
                        {{ fmt(n / 100) }}
                    </option>
                </select></label
            >
            <label
                >Разных текстов<input
                    v-model.number="options.count"
                    type="number"
                    min="2"
                    max="100"
                    required
            /></label>
            <label
                >Зерно генератора<input
                    v-model.number="options.seed"
                    type="number"
                    min="0"
                    max="9999"
                    required
            /></label>
            <button type="submit" class="primary" :aria-disabled="!ready">Обучить 7 моделей</button>
            <button type="button" @click="reset">Сбросить настройки</button>
        </fieldset>
    </form>
</template>

<style scoped>
.controls {
    border: 0;
    margin: 0 0 16px;
    padding: 0;
    align-items: end;
    min-width: 0;
}
.controls label {
    display: grid;
    gap: 4px;
    font-size: 14px;
}
.controls input,
.controls select {
    width: 100%;
    max-width: 145px;
    min-height: 36px;
}
</style>

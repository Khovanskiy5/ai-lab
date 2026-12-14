<script setup lang="ts">
import { computed } from "vue";

import type { Shift } from "../model/experiment";
import { signed } from "../model/numbers";

const shift = defineModel<Shift>({ required: true });
const groups = computed(() => [
    { name: "Для расчёта", pairs: shift.value.train, min: 2, max: 5 },
    { name: "Для проверки", pairs: shift.value.test, min: 1, max: 3 },
]);
function reset(): void {
    shift.value.strength = 0;
}
</script>

<template>
    <p>
        Какая разница между примерами повторяется в новых парах? Заполните столбцы «плюс» и «минус»
        в одном порядке. Лучше сохранить одинаковые окончания. До 24 токенов на фразу, без повторов.
    </p>
    <div class="columns">
        <div v-for="group in groups" :key="group.name">
            <div class="row between">
                <h3>{{ group.name }}</h3>
                <button
                    class="link"
                    type="button"
                    :disabled="group.pairs.length >= group.max"
                    @click="() => group.pairs.push(['', ''])"
                >
                    Добавить пару
                </button>
            </div>
            <div v-for="(pair, i) in group.pairs" :key="i" class="pair-fields">
                <label v-for="(name, j) in ['Плюс', 'Минус']" :key="name">
                    <span v-if="!i">{{ name }}</span>
                    <input
                        v-model="pair[j]"
                        class="phrase"
                        type="text"
                        :aria-label="`${group.name}, ${name}, пара ${i + 1}`"
                        required
                        maxlength="400"
                    />
                </label>
                <button
                    type="button"
                    :aria-label="`Удалить пару ${i + 1}: ${group.name}`"
                    :disabled="group.pairs.length <= group.min"
                    @click="() => group.pairs.splice(i, 1)"
                >
                    ×
                </button>
            </div>
        </div>
    </div>
    <p>
        После выбранного слоя прибавим к последнему вектору новой фразы среднюю разность «плюс −
        минус», умноженную на силу. Ноль оставляет прогноз без изменений, отрицательная сила
        обращает сдвиг.
    </p>
    <div class="row inputs">
        <label class="grow"
            >Новая фраза<input
                v-model="shift.prompt"
                class="phrase"
                type="text"
                required
                maxlength="400"
        /></label>
        <label
            >Слой<select v-model="shift.layer">
                <option v-for="n in 24" :key="n" :value="n">{{ n }}</option>
            </select></label
        >
        <label class="grow"
            >Сила: {{ signed(shift.strength)
            }}<input v-model.number="shift.strength" type="range" min="-2" max="2" step="0.1"
        /></label>
        <button type="button" @click="reset">Обнулить</button>
    </div>
</template>

<style scoped src="../styles/columns.css"></style>

<style scoped src="../styles/fields.css"></style>

<style scoped>
.pair-fields {
    display: grid;
    align-items: end;
    grid-template-columns: repeat(2, minmax(0, 1fr)) auto;
    gap: 6px;
    margin-top: 6px;
}
</style>

<style scoped src="../styles/range.css"></style>

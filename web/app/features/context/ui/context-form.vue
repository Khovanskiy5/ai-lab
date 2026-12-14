<script setup lang="ts">
import TermHint from "../../tutorial/ui/term-hint.vue";
import { actions, type Tab, tabs } from "../model/context";
import type { Experiment } from "../model/experiment";
import DirectionFields from "./direction-fields.vue";

const form = defineModel<Experiment>({ required: true });
const tab = defineModel<Tab>("tab", { required: true });
defineProps<{
    /** Можно запросить расчёт. */ available: boolean;
    /** Параметры изменились после расчёта. */ dirty: boolean;
}>();
const emit = defineEmits<{ calculate: [] }>();
function calculate(): void {
    emit("calculate");
}
function swap(): void {
    const { a, b } = form.value;
    form.value = { ...form.value, a: b, b: a };
}
</script>

<template>
    <nav class="row" aria-label="Опыты с контекстом">
        <button
            v-for="(name, key) in tabs"
            :key="key"
            type="button"
            :aria-pressed="tab === key"
            @click="() => (tab = key)"
        >
            {{ name }}
        </button>
    </nav>
    <form @submit.prevent="calculate">
        <DirectionFields v-if="tab === 'direction'" v-model="form.shift" />
        <template v-else>
            <p v-if="tab === 'context'">
                Как имя функции меняет представление «a»? Введите две строки с одинаковым последним
                фрагментом. Сравним его числовую запись до и после каждого этапа. До 48 токенов на
                фразу. <TermHint name="context" />
            </p>
            <p v-else>
                Заменим в B один вектор после блока на вектор из A в той же позиции. Для каждой
                ячейки заново получим прогноз следующего токена. Нужны тексты одинаковой длины, до
                12 токенов. <TermHint name="change" />
            </p>
            <div class="row inputs">
                <label class="grow"
                    >A · источник<input
                        v-model="form.a"
                        class="phrase"
                        type="text"
                        required
                        maxlength="400"
                /></label>
                <label class="grow"
                    >B · сравнение<input
                        v-model="form.b"
                        class="phrase"
                        type="text"
                        required
                        maxlength="400"
                /></label>
                <button type="button" @click="swap">Поменять A и B</button>
                <label v-if="tab === 'patch'"
                    >Слои
                    <select v-model="form.start">
                        <option :value="0">Обзор · 8 из 24</option>
                        <option v-for="n in [1, 9, 17]" :key="n" :value="n">
                            {{ `${n}–${n + 7}` }}
                        </option>
                    </select>
                </label>
            </div>
        </template>
        <div class="row actions">
            <button type="submit" class="primary" :aria-disabled="!available">
                {{ actions[tab] }}
            </button>
            <small v-if="dirty">Поля изменены. Ниже — предыдущий расчёт.</small>
        </div>
    </form>
</template>

<style scoped src="../styles/fields.css"></style>

<style scoped>
.actions {
    margin-top: 14px;
}
</style>

<style scoped src="../styles/range.css"></style>

<script setup lang="ts">
import { computed } from "vue";

import { type Pass } from "../../../contracts/trace";
import TermHint from "./term-hint.vue";

const { pass } = defineProps<{
    /** Доступные результаты одного прохода. */
    pass: Pass | undefined;
    /** Текущий шаг учебника. */
    step: number;
    /** Длина вектора токена. */
    width: number;
    /** Число слоёв трансформера. */
    count: number;
}>();
const emit = defineEmits<{ open: [layer: number] }>();
const last = computed(() => pass?.tokens.at(-1));
function inspect(): void {
    emit("open", 1);
}
</script>
<template>
    <template v-if="step === 0">
        <h3>Сколько фрагментов в этой фразе? <TermHint name="token" /></h3>
        <p>
            Модель читает текст по кусочкам. Такой кусочек называют токеном. Слово может занять
            несколько токенов. Номер под каждым из них — его адрес в таблице, а не мера важности.
        </p>
        <template v-if="pass"
            ><div class="row">
                <div v-for="(token, i) in pass.tokens" :key="i" class="piece">
                    <b>{{ token }}</b
                    ><small>№ {{ pass.token_ids[i] }}</small>
                </div>
            </div>
            <p>
                Всего: {{ pass.tokens.length }}. ␣ означает пробел. Чтобы предсказать продолжение,
                модель уточняет запись последнего фрагмента <code>{{ last }}</code> с учётом всей
                фразы.
            </p></template
        >
    </template>
    <template v-else-if="step === 1">
        <h3>Как превратить фрагмент в числа? <TermHint name="vector" /></h3>
        <p>
            По номеру токена модель достаёт из обученной таблицы строку из {{ width }} чисел. Такой
            список называют вектором. Это начальная запись токена, ещё без соседних слов.
        </p>
        <p v-if="pass">
            Для {{ pass.tokens.length }} позиций получилась таблица {{ pass.tokens.length }} ×
            {{ width }}. На каждом из {{ count }} слоёв размер записи сохраняется, а числа меняются.
        </p>
        <button v-if="pass?.layers[0]" type="button" @click="inspect">
            Показать числа последнего токена
        </button>
    </template>
</template>
<style scoped>
.piece {
    display: grid;
    border-radius: 8px;
    padding: 8px 12px;
    background: var(--color-wash);
}
.piece small {
    font-size: 12px;
}
</style>

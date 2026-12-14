<script setup lang="ts">
import { computed, reactive, ref, shallowRef, watch } from "vue";

import type { PanelEvents, PanelProps } from "../../../contracts/workspace";
import { session } from "../../debugger/model/session";
import TermHint from "../../tutorial/ui/term-hint.vue";
import { experiment, groups, type Operation, options } from "../model/experiment";
import { type Diagnosis, type Edit, result } from "../model/results";
import EditView from "./edit-view.vue";
import ErrorView from "./error-view.vue";

const { ready: isReady, pending: isPending, signal, active: isActive } = defineProps<PanelProps>();
const emit = defineEmits<PanelEvents>();
const { layer_count: layers, run, prompt } = session();
const mode = ref<Operation>("edit");
const form = reactive(experiment());
const edit = shallowRef<Edit>();
const diagnosis = shallowRef<Diagnosis>();
const isEdit = computed(() => mode.value === "edit");
const canSend = computed(() => isReady && isActive && !isPending);
watch(
    () => signal,
    (reply) => {
        if (!result(reply)) {
            return;
        }
        if (reply.operation === "edit") {
            edit.value = reply;
        } else {
            diagnosis.value = reply;
        }
    },
    { immediate: true },
);
function inspect(): void {
    mode.value = "edit";
}
function diagnose(): void {
    mode.value = "errors";
}
function copy(): void {
    form.prompt = run.value?.prompt ?? prompt.value;
}
function launch(): void {
    if (canSend.value) {
        emit("request", options(form, mode.value));
    }
}
</script>
<template>
    <section>
        <div class="row between">
            <h2>Знания и ошибки</h2>
            <div class="row modes">
                <button type="button" :aria-pressed="isEdit" @click="inspect">
                    Проверить ассоциацию
                </button>
                <button type="button" :aria-pressed="!isEdit" @click="diagnose">
                    Разобрать ошибку
                </button>
            </div>
        </div>
        <p>
            <template v-if="isEdit"
                >Временно изменим связь между фразой и продолжением. Проверим, затронула ли правка
                другие фразы. <TermHint name="edit"
            /></template>
            <template v-else
                >Проверим, на каком этапе один вариант обошёл другой. <TermHint name="rank"
            /></template>
            Каждый вариант — один фрагмент текста. Учитывайте начальный пробел (␣).
        </p>
        <template v-if="isEdit">
            <p>
                По одной фразе на строку. Для поиска слоя и ключа нужны 2–4 учебные фразы. Отдельно
                задайте по 1–4 перефразировки и посторонних примера для проверки переноса и побочных
                эффектов.
            </p>
            <div class="samples">
                <label v-for="(title, group) in groups" :key="group">
                    {{ title }}<textarea v-model="form[group]" rows="3" maxlength="1603" />
                </label>
            </div>
        </template>
        <template v-else>
            <label>Начало фразы<textarea v-model="form.prompt" maxlength="400" /></label>
            <button type="button" @click="copy">Взять фразу из отладчика</button>
            <p>
                Без эталона оставьте оба кандидата пустыми: сравним двух лидеров без оценки
                правильности.
            </p>
        </template>
        <div class="row options">
            <label
                >{{ isEdit ? "Цель" : "Эталон" }} <input v-model="form.first" type="text"
            /></label>
            <label
                >{{ isEdit ? "Соперник" : "Ошибочный вариант" }}
                <input v-model="form.second" type="text"
            /></label>
            <label
                >Слой
                <select v-model="form.layer">
                    <option :value="0">
                        {{ isEdit ? "Максимальный сдвиг MLP" : "Последняя смена лидера" }}
                    </option>
                    <option v-for="i in layers" :key="i" :value="i">{{ i }}</option>
                </select>
            </label>
            <label v-if="isEdit"
                >Сила, ‰
                <input v-model.number="form.strength" type="number" min="0" max="10" step="1" />
            </label>
        </div>
        <p v-if="isEdit">
            Временная правка ранга 1: от 0 до 10 тысячных нормы матрицы. Ноль — контроль без правки.
            Веса не сохраняются.
        </p>
        <p v-else>
            Пропустим один блок на всех позициях. Если лидер не менялся, автовыбор проверит
            последний блок.
        </p>
        <button type="button" class="primary" :disabled="!canSend" @click="launch">
            {{ isEdit ? "Найти слой и проверить правку" : "Сравнить с пропуском блока" }}
        </button>
        <span role="status">{{ isPending ? " Идёт расчёт…" : "" }}</span>
    </section>
    <EditView v-if="isEdit && edit" :data="edit" />
    <ErrorView v-if="!isEdit && diagnosis" :data="diagnosis" />
</template>
<style scoped>
.samples {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
    gap: 1rem;
}
input[type="text"] {
    inline-size: 9rem;
}
</style>

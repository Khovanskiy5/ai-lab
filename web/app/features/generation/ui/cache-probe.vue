<script setup lang="ts">
import type { Cache } from "../model/generation";
import CacheReport from "./cache-report.vue";

const position = defineModel<number>({ required: true });
defineProps<{
    /** Токены текущей ветви. */ tokens: string[];
    /** Измерения выбранной ветви. */ cache: Cache | undefined;
    /** Модель занята. */ blocked: boolean;
}>();
const emit = defineEmits<{ probe: [] }>();
function probe(): void {
    emit("probe");
}
</script>

<template>
    <section>
        <h2>KV-кэш: что запомнила модель</h2>
        <p>
            К текущему контексту добавим один и тот же токен — лидера без фильтров. Сравним прогноз
            следующего токена. В третьем проходе обнулим ключи и значения одной позиции во всех
            слоях, не удаляя её из внимания.
        </p>
        <div class="row">
            <label
                >Позиция
                <select v-model="position" :disabled="blocked">
                    <option v-for="(token, i) in tokens" :key="i" :value="i">
                        {{ `${i + 1} · ${token}` }}
                    </option>
                </select>
            </label>
            <button type="button" :disabled="blocked" @click="probe">Измерить и обнулить</button>
        </div>
        <CacheReport v-if="cache && cache.position === position" :cache="cache" :tokens="tokens" />
    </section>
</template>

<script setup lang="ts">
import { computed } from "vue";

import { percent } from "../../../contracts/trace";
import type { Detail, Patch, Selection } from "../model/context";
import PatchDetail from "./patch-detail.vue";
import PatchGrid from "./patch-grid.vue";

const selection = defineModel<Selection>({ required: true });
const { map, detail } = defineProps<{
    /** Эффект замены по слоям и позициям. */ map: Patch;
    /** Последний детальный расчёт. */ detail: Detail | undefined;
    /** Запрос недоступен или поля изменены. */ blocked: boolean;
}>();
const emit = defineEmits<{ inspect: [] }>();
const selected = computed(
    () =>
        map.rows.find((row) => row.layer === selection.value.layer)?.cells[
            selection.value.position - 1
        ],
);
const matches = computed(
    () => detail?.layer === selection.value.layer && detail.position === selection.value.position,
);
function inspect(): void {
    emit("inspect");
}
</script>

<template>
    <section>
        <h3>Перенос A → B · изменение вероятности {{ map.source.leader }}</h3>
        <p>
            В каждой ячейке — разница с B без переноса, в процентных пунктах. Столбцы идут по
            позициям, сверху токен A, снизу B. Нажмите ячейку, чтобы выбрать слой и позицию для
            разбора.
        </p>
        <PatchGrid v-model="selection" :map="map" />
        <div v-if="selected" class="readout row between">
            <div role="status">
                <b
                    >Слой {{ selection.layer }} · позиция {{ selection.position }} ·
                    {{ map.tokens_a[selection.position - 1] }} →
                    {{ map.tokens_b[selection.position - 1] }}</b
                >
                <div>
                    {{ percent(map.base.probability) }} → {{ percent(selected.probability) }} ·
                    место {{ selected.rank }} · лидер {{ selected.leader }}
                </div>
            </div>
            <button type="button" :disabled="blocked" @click="inspect">
                Разобрать головы и MLP
            </button>
        </div>
        <p>
            Это эффект конкретной замены на этой паре, а не указание, где хранится знание. После
            слоя {{ map.total }} перенос в последней позиции просто воспроизводит прогноз A, а в
            остальных уже не влияет на него. Это контроль.
        </p>
        <PatchDetail v-if="detail && matches" :detail="detail" />
    </section>
</template>

<style scoped src="../styles/readout.css"></style>

<script setup>
import { RouterLink, useRouter } from 'vue-router'
import { logout, useSession } from '../services/session'

const router = useRouter()
const { currentUser } = useSession()

const stats = [
  { icon: 'CP', label: 'Cupons ativos', value: '24', trend: '+3 desde ontem', accent: 'red' },
  {
    icon: 'RS',
    label: 'Cupons resgatados',
    value: '1.468',
    trend: '+12% vs mes anterior',
    accent: 'red',
  },
  {
    icon: 'CL',
    label: 'Clientes cadastrados',
    value: '8.632',
    trend: '+7% vs mes anterior',
    accent: 'red',
  },
  {
    icon: 'PT',
    label: 'Pontos emitidos',
    value: '125.340',
    trend: '+18% vs mes anterior',
    accent: 'red',
  },
]

const coupons = [
  {
    code: 'BEMVINDO10',
    discount: '10% OFF',
    type: 'Percentual',
    validity: '31/05/2025',
    maxUse: '500',
    status: 'Ativo',
    tone: 'success',
  },
  {
    code: 'PIZZA20',
    discount: '20% OFF',
    type: 'Percentual',
    validity: '25/05/2025',
    maxUse: '300',
    status: 'Ativo',
    tone: 'success',
  },
  {
    code: 'FRETEGRATIS',
    discount: 'Frete Gratis',
    type: 'Frete',
    validity: '31/05/2025',
    maxUse: '1.000',
    status: 'Ativo',
    tone: 'success',
  },
  {
    code: 'FAMILIA15',
    discount: '15% OFF',
    type: 'Percentual',
    validity: '15/06/2025',
    maxUse: '400',
    status: 'Agendado',
    tone: 'warning',
  },
  {
    code: 'SOBREMESAS',
    discount: 'R$ 5,00 OFF',
    type: 'Valor fixo',
    validity: '10/05/2025',
    maxUse: '200',
    status: 'Expirado',
    tone: 'muted',
  },
]

const topCoupons = [
  { code: 'FRETEGRATIS', rescues: 512, width: '100%' },
  { code: 'PIZZA20', rescues: 328, width: '74%' },
  { code: 'BEMVINDO10', rescues: 214, width: '58%' },
  { code: 'FAMILIA15', rescues: 187, width: '51%' },
  { code: 'SOBREMESAS', rescues: 134, width: '38%' },
]

const chartPoints = [
  { left: '2%', bottom: '18%' },
  { left: '12%', bottom: '34%' },
  { left: '22%', bottom: '48%' },
  { left: '32%', bottom: '37%' },
  { left: '42%', bottom: '61%' },
  { left: '52%', bottom: '42%' },
  { left: '62%', bottom: '56%' },
  { left: '72%', bottom: '46%' },
  { left: '82%', bottom: '36%' },
  { left: '92%', bottom: '82%' },
]

function formatDate(date) {
  if (!date) {
    return '-'
  }

  return new Date(date).toLocaleDateString('pt-BR')
}

function handleLogout() {
  logout()
  router.push({ name: 'home' })
}
</script>

<template>
  <main class="admin-page">
    <section class="admin-shell">
      <header class="admin-topbar">
        <div class="admin-brand-cluster">
          <RouterLink class="brand-mark admin-brand-link" to="/">
            
          </RouterLink>

          <div class="admin-title-wrap">
            <p class="admin-panel-kicker">Painel</p>
            <h1>Painel ADM</h1>
          </div>
        </div>

        <div class="admin-topbar-actions">
          <button type="button" class="admin-bell-button" aria-label="Notificacoes">
            AL
            <span class="admin-bell-badge">3</span>
          </button>

          <div class="admin-user-pill">
            <div class="admin-user-avatar">AD</div>
            <div class="admin-user-copy">
              <strong>{{ currentUser?.name || currentUser?.email || 'Admin Rosso' }}</strong>
              <span>Administrador</span>
            </div>
          </div>

          <button type="button" class="login-nav-button admin-logout-button" @click="handleLogout">
            Sair
          </button>
        </div>
      </header>

      <section class="admin-stats-grid" aria-label="Indicadores">
        <article v-for="stat in stats" :key="stat.label" class="admin-stat-card">
          <span class="admin-stat-icon">{{ stat.icon }}</span>
          <div class="admin-stat-copy">
            <span class="admin-stat-label">{{ stat.label }}</span>
            <strong :class="['admin-stat-value', `admin-stat-value-${stat.accent}`]">
              {{ stat.value }}
            </strong>
            <small>{{ stat.trend }}</small>
          </div>
        </article>
      </section>

      <section class="admin-main-grid">
        <div class="admin-left-column">
          <div class="admin-section-header">
            <div>
              <p class="admin-section-kicker">Area administrativa</p>
              <h2>Gerenciar cupons</h2>
            </div>

            <button type="button" class="admin-primary-button">+ Novo cupom</button>
          </div>

          <section class="admin-panel-card admin-coupons-card">
            <div class="admin-filters-row">
              <label class="admin-input-shell admin-search-shell">
                <span>SR</span>
                <input type="text" placeholder="Buscar cupom..." />
              </label>

              <select class="admin-select-shell">
                <option>Status: Todos</option>
              </select>

              <select class="admin-select-shell">
                <option>Tipo: Todos</option>
              </select>

              <button type="button" class="admin-secondary-button">Limpar filtros</button>
            </div>

            <div class="admin-table-wrap">
              <table class="admin-table">
                <thead>
                  <tr>
                    <th>Codigo</th>
                    <th>Desconto</th>
                    <th>Tipo</th>
                    <th>Validade</th>
                    <th>Uso max.</th>
                    <th>Status</th>
                    <th>Acoes</th>
                  </tr>
                </thead>

                <tbody>
                  <tr v-for="coupon in coupons" :key="coupon.code">
                    <td class="admin-table-code">
                      <span class="admin-table-ticket">TK</span>
                      <strong>{{ coupon.code }}</strong>
                    </td>
                    <td>{{ coupon.discount }}</td>
                    <td>{{ coupon.type }}</td>
                    <td>{{ coupon.validity }}</td>
                    <td>{{ coupon.maxUse }}</td>
                    <td>
                      <span :class="['admin-status-badge', `admin-status-badge-${coupon.tone}`]">
                        {{ coupon.status }}
                      </span>
                    </td>
                    <td>
                      <div class="admin-table-actions">
                        <button type="button" aria-label="Editar">ED</button>
                        <button type="button" aria-label="Duplicar">CP</button>
                        <button type="button" aria-label="Pausar">PA</button>
                        <button type="button" aria-label="Excluir">DL</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div class="admin-table-footer">
              <span>Mostrando 1 a 5 de 24 cupons</span>

              <div class="admin-pagination">
                <button type="button">«</button>
                <button type="button" class="admin-pagination-active">1</button>
                <button type="button">2</button>
                <button type="button">3</button>
                <button type="button">5</button>
                <button type="button">»</button>
              </div>

              <select class="admin-page-size">
                <option>5 por pagina</option>
              </select>
            </div>
          </section>

          <section class="admin-panel-card admin-form-card">
            <div class="admin-form-header">
              <div>
                <p class="admin-section-kicker">Placeholder visual</p>
                <h2>Criar / editar cupom</h2>
              </div>
              <button type="button" class="admin-close-button" aria-label="Fechar">X</button>
            </div>

            <div class="admin-form-grid">
              <label class="admin-field">
                <span>Codigo do cupom</span>
                <input type="text" value="BEMVINDO10" />
              </label>
              <label class="admin-field">
                <span>Tipo de desconto</span>
                <select>
                  <option>Percentual</option>
                </select>
              </label>
              <label class="admin-field">
                <span>Valor do desconto</span>
                <div class="admin-inline-field">
                  <input type="text" value="10" />
                  <span>%</span>
                </div>
              </label>
              <label class="admin-field">
                <span>Pedido minimo (R$)</span>
                <input type="text" value="50,00" />
              </label>
              <label class="admin-field">
                <span>Validade ate</span>
                <input type="text" value="31/05/2025" />
              </label>
              <label class="admin-field">
                <span>Uso maximo</span>
                <input type="text" value="500" />
              </label>
              <label class="admin-field">
                <span>Uso por cliente</span>
                <select>
                  <option>1 vez</option>
                </select>
              </label>
              <label class="admin-field">
                <span>Publico alvo</span>
                <select>
                  <option>Todos os clientes</option>
                </select>
              </label>
              <label class="admin-field">
                <span>Status</span>
                <select>
                  <option>Ativo</option>
                </select>
              </label>
            </div>

            <div class="admin-form-actions">
              <div class="admin-form-meta">
                <span>{{ currentUser?.email || 'admin@rosso.com' }}</span>
                <small>Conta criada em {{ formatDate(currentUser?.created_at) }}</small>
              </div>

              <div class="admin-form-buttons">
                <button type="button" class="admin-secondary-button">Cancelar</button>
                <button type="button" class="admin-primary-button">Salvar cupom</button>
              </div>
            </div>
          </section>
        </div>

        <aside class="admin-right-column">
          <section class="admin-panel-card admin-chart-card">
            <div class="admin-card-heading">
              <h3>Resgates nos ultimos 7 dias</h3>
              <span class="admin-card-accent">*</span>
            </div>

            <div class="admin-chart">
              <div class="admin-chart-grid">
                <span>400</span>
                <span>300</span>
                <span>200</span>
                <span>100</span>
                <span>0</span>
              </div>
              <div class="admin-chart-area">
                <span
                  v-for="(point, index) in chartPoints"
                  :key="`${point.left}-${point.bottom}`"
                  class="admin-chart-point"
                  :style="{ left: point.left, bottom: point.bottom }"
                >
                  <small v-if="index === chartPoints.length - 1" class="admin-chart-callout">
                    354 resgates
                  </small>
                </span>
                <div class="admin-chart-fill" />
              </div>
              <div class="admin-chart-labels">
                <span>30/04</span>
                <span>01/05</span>
                <span>02/05</span>
                <span>03/05</span>
                <span>04/05</span>
                <span>05/05</span>
                <span>06/05</span>
              </div>
            </div>
          </section>

          <section class="admin-panel-card admin-top-coupons-card">
            <div class="admin-card-heading">
              <h3>Top cupons</h3>
              <span class="admin-card-accent">*</span>
            </div>

            <ol class="admin-top-list">
              <li
                v-for="(coupon, index) in topCoupons"
                :key="coupon.code"
                class="admin-top-item"
              >
                <span class="admin-top-rank">{{ index + 1 }}</span>
                <span class="admin-top-code">{{ coupon.code }}</span>
                <div class="admin-top-bar">
                  <span :style="{ width: coupon.width }" />
                </div>
                <span class="admin-top-value">{{ coupon.rescues }} resgates</span>
              </li>
            </ol>
          </section>

          <section class="admin-illustration-card">
            <div class="admin-illustration-burst" />
            <div class="admin-illustration-figure">ADM</div>
            <div class="admin-illustration-copy">
              <strong>Espaco reservado</strong>
              <span>para ilustracao do painel</span>
            </div>
          </section>
        </aside>
      </section>
    </section>
  </main>
</template>

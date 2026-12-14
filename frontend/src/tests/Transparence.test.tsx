import { render, screen, waitFor } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import Transparence from '../pages/Transparence'
import { api } from '../api/client'

vi.mock('../api/client', () => ({
  api: {
    metriquesModele: vi.fn(),
  },
  ApiError: class extends Error {
    public status: number
    constructor(status: number, msg: string) {
      super(msg)
      this.status = status
    }
  },
}))

const METRIQUES_EXEMPLE = {
  split_aleatoire: {
    resultats: {
      gradient_boosting: { auc: 0.8254, f1: 0.6269, precision: 0.7614, rappel: 0.5327 },
    },
  },
  split_temporel: {
    resultats: {
      gradient_boosting: { auc: 0.7914, f1: 0.6100, precision: 0.7200, rappel: 0.5100 },
    },
  },
  bootstrap_v4: {
    aleatoire: {
      auc_obs: 0.8254,
      ic95_auc: [0.814, 0.8372],
      lift10_obs: 3.0195,
      ic95_lift10: [2.9126, 3.1423],
      diff_auc_obs: 0.0467,
      ic95_diff_auc: [0.038, 0.0556],
      diff_inclut_zero: false,
    },
    temporel: {
      auc_obs: 0.7914,
      ic95_auc: [0.7838, 0.7984],
      lift10_obs: 2.7223,
      ic95_lift10: [2.6647, 2.7848],
      diff_auc_obs: 0.0187,
      ic95_diff_auc: [0.0122, 0.0248],
      diff_inclut_zero: false,
    },
  },
  equite: {
    ecarts_auc_max: { genre: 0.0278, situation_handicap: 0.0328, imd_band: 0.0463, age_band: 0.0837 },
  },
  simulation_utilite: {
    aleatoire: {
      top_1pct: {
        pct: 0.01, k_obs: 65,
        precision_obs: { aleatoire: 0.302, heuristique: 0.763, modele: 1.0, file_action: 0.677 },
        diff_modele_vs_heuristique: { ic95_lower: 0.146, ic95_upper: 0.325, etabli: true },
      },
    },
    temporel: {},
  },
  tache_42_ccc: {
    auc_temporel_tout_2014: 0.7950,
    n_test_tout_2014: 19064,
    auc_temporel_sans_ccc: 0.7972,
    n_test_sans_ccc: 14630,
    diff_auc_obs: -0.0022,
    ic95_diff: [-0.0053, 0.0011],
    ic95_inclut_zero: true,
  },
}

describe('Transparence', () => {
  beforeEach(() => {
    vi.mocked(api.metriquesModele).mockResolvedValue(METRIQUES_EXEMPLE)
  })

  it('affiche le titre de la page', () => {
    render(<Transparence />, { wrapper: MemoryRouter })
    expect(screen.getByText(/transparence du modèle/i)).toBeInTheDocument()
  })

  it("affiche l'avertissement indice non calibré", () => {
    render(<Transparence />, { wrapper: MemoryRouter })
    expect(screen.getByText(/indice de risque non calibré/i)).toBeInTheDocument()
  })

  it('affiche les AUC des deux protocoles après chargement', async () => {
    render(<Transparence />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getAllByText('0.8254').length).toBeGreaterThan(0)
      expect(screen.getAllByText('0.7914').length).toBeGreaterThan(0)
    })
  })

  it('affiche les écarts équité', async () => {
    render(<Transparence />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText('age_band')).toBeInTheDocument()
      expect(screen.getByText('0.0837')).toBeInTheDocument()
    })
  })

  it('affiche la conclusion CCC non établi', async () => {
    render(<Transparence />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText(/aucun effet statistiquement établi/i)).toBeInTheDocument()
    })
  })

  it('affiche la section limites', () => {
    render(<Transparence />, { wrapper: MemoryRouter })
    expect(screen.getByText(/limites à connaître/i)).toBeInTheDocument()
  })

  it("affiche une alerte en cas d'erreur API", async () => {
    vi.mocked(api.metriquesModele).mockRejectedValueOnce(new Error('Serveur indisponible'))
    render(<Transparence />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText(/impossible de charger/i)).toBeInTheDocument()
    })
  })
})

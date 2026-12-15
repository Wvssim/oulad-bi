import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import Score from '../pages/Score'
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

const METRIQUES = {
  split_aleatoire: {
    resultats: { gradient_boosting: { auc: 0.8254, f1: 0.6269, precision: 0.7614, rappel: 0.5327 } },
  },
  split_temporel: {
    resultats: { gradient_boosting: { auc: 0.7914, f1: 0.6088, precision: 0.7385, rappel: 0.5179 } },
  },
  bootstrap_v4: {
    aleatoire: {
      auc_obs: 0.8254, ic95_auc: [0.814, 0.8372],
      lift10_obs: 3.0195, ic95_lift10: [2.9126, 3.1423],
      diff_auc_obs: 0.0467, ic95_diff_auc: [0.038, 0.0556],
      diff_inclut_zero: false,
    },
    temporel: {
      auc_obs: 0.7914, ic95_auc: [0.7838, 0.7984],
      lift10_obs: 2.7223, ic95_lift10: [2.6647, 2.7848],
      diff_auc_obs: 0.0187, ic95_diff_auc: [0.0122, 0.0248],
      diff_inclut_zero: false,
    },
  },
  ablation_v4: {
    aleatoire: {
      reference: { auc: 0.8254, fpr_imd_0_10: 0.1377, fpr_imd_90_100: 0.0275 },
      sans_TOUTES: { auc: 0.8208, d_auc: -0.0046, fpr_imd_0_10: 0.1377, fpr_imd_90_100: 0.03 },
    },
  },
  equite: {
    ecarts_auc_max: { genre: 0.0278, imd_band: 0.0463, age_band: 0.0837 },
    details: {
      age_band: [
        { groupe: '55<=', n: 42, auc: 0.7427 },
      ],
    },
  },
  simulation_utilite: {
    temporel: {
      top_5pct: {
        pct: 0.05, k_obs: 953,
        precision_obs: { aleatoire: 0.3378, heuristique: 0.7928, modele: 0.9538, file_action: 0.5687 },
        diff_modele_vs_heuristique: { ic95_lower: 0.134, ic95_upper: 0.184, etabli: true },
      },
    },
    aleatoire: {
      top_1pct: { pct: 0.01, k_obs: 65, precision_obs: { aleatoire: 0.302, heuristique: 0.763, modele: 1.0, file_action: 0.677 }, diff_modele_vs_heuristique: { ic95_lower: 0.146, ic95_upper: 0.325, etabli: true } },
      top_2pct: { pct: 0.02, k_obs: 129, precision_obs: { aleatoire: 0.302, heuristique: 0.798, modele: 0.984, file_action: 0.667 }, diff_modele_vs_heuristique: { ic95_lower: 0.136, ic95_upper: 0.268, etabli: true } },
      top_5pct: { pct: 0.05, k_obs: 324, precision_obs: { aleatoire: 0.302, heuristique: 0.785, modele: 0.966, file_action: 0.590 }, diff_modele_vs_heuristique: { ic95_lower: 0.137, ic95_upper: 0.221, etabli: true } },
      top_10pct: { pct: 0.1, k_obs: 647, precision_obs: { aleatoire: 0.302, heuristique: 0.818, modele: 0.913, file_action: 0.507 }, diff_modele_vs_heuristique: { ic95_lower: 0.071, ic95_upper: 0.119, etabli: true } },
    },
  },
  tache_42_ccc: {
    auc_temporel_tout_2014: 0.795,
    n_test_tout_2014: 19064,
    auc_temporel_sans_ccc: 0.7972,
    n_test_sans_ccc: 14630,
    diff_auc_obs: -0.0022,
    ic95_diff: [-0.0053, 0.0011],
    ic95_inclut_zero: true,
  },
}

describe('Score', () => {
  beforeEach(() => {
    vi.mocked(api.metriquesModele).mockResolvedValue(METRIQUES)
  })

  it('affiche le titre principal', () => {
    render(<Score />, { wrapper: MemoryRouter })
    expect(screen.getByText(/comprendre le score/i)).toBeInTheDocument()
  })

  it('affiche la section "À quoi ça sert"', () => {
    render(<Score />, { wrapper: MemoryRouter })
    expect(screen.getByText(/à quoi ça sert/i)).toBeInTheDocument()
    expect(screen.getByText(/4 premières semaines/i)).toBeInTheDocument()
  })

  it('affiche la section "Comment le lire" avec avertissement non-calibré', () => {
    render(<Score />, { wrapper: MemoryRouter })
    expect(screen.getByText(/comment le lire/i)).toBeInTheDocument()
    expect(screen.getByText(/indice de risque relatif/i)).toBeInTheDocument()
  })

  it('affiche le graphique barres après chargement', async () => {
    render(<Score />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getAllByText(/au hasard/i).length).toBeGreaterThan(0)
      expect(screen.getAllByText(/règle simple/i).length).toBeGreaterThan(0)
      expect(screen.getAllByText(/gradient boosting/i).length).toBeGreaterThan(0)
    })
  })

  it('affiche la section "Ce qu\'il ne sait pas" avec les limites correctes', () => {
    render(<Score />, { wrapper: MemoryRouter })
    expect(screen.getByRole('heading', { name: /ce qu'il ne sait pas/i })).toBeInTheDocument()
    expect(screen.getAllByText(/55 ans et plus/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/n\s*=\s*42/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/variables sensibles utilisées/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/36 %/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/aucune mesure d'impact/i).length).toBeGreaterThan(0)
  })

  it('affiche la section équité avec données ablation', async () => {
    render(<Score />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText(/équité/i)).toBeInTheDocument()
      expect(screen.getByText(/imd 0–10 %/i)).toBeInTheDocument()
    })
  })

  it('la section technique est repliée par défaut', () => {
    render(<Score />, { wrapper: MemoryRouter })
    expect(screen.getByText(/voir les détails techniques/i)).toBeInTheDocument()
    // Le titre "Performance" ne doit pas être visible avant d'ouvrir
    expect(screen.queryByText(/deux protocoles/i)).not.toBeInTheDocument()
  })

  it('ouvre la section technique au clic', async () => {
    render(<Score />, { wrapper: MemoryRouter })
    const bouton = screen.getByRole('button', { name: /voir les détails techniques/i })
    fireEvent.click(bouton)
    expect(screen.getByText(/deux protocoles/i)).toBeInTheDocument()
  })

  it('la section technique mentionne la règle simple correctement', async () => {
    render(<Score />, { wrapper: MemoryRouter })
    const bouton = screen.getByRole('button', { name: /voir les détails techniques/i })
    fireEvent.click(bouton)
    await waitFor(() => {
      expect(screen.getByText(/inactivité, retards et note/i)).toBeInTheDocument()
    })
  })

  it('la section CCC précise que l\'AUC vient du modèle réentraîné', async () => {
    render(<Score />, { wrapper: MemoryRouter })
    const bouton = screen.getByRole('button', { name: /voir les détails techniques/i })
    fireEvent.click(bouton)
    await waitFor(() => {
      expect(screen.getByText(/réentraîné sur 2013/i)).toBeInTheDocument()
    })
  })

  it("affiche une alerte en cas d'erreur API mais reste utilisable", async () => {
    vi.mocked(api.metriquesModele).mockRejectedValueOnce(new Error('Serveur indisponible'))
    render(<Score />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText(/métriques indisponibles/i)).toBeInTheDocument()
    })
    // La page reste visible
    expect(screen.getByText(/à quoi ça sert/i)).toBeInTheDocument()
  })
})

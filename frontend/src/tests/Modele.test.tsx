import { render, screen, waitFor } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import Modele from '../pages/Modele'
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
  disponible: true,
  version: 'v2',
  date_entrainement: '2026-12-12',
  modele_retenu: 'Gradient Boosting',
  fenetre_features: 'Semaines 1-4',
  cible: 'abandon',
  n_inscriptions_total: 32593,
  audit_fuite: 'Aucune fuite temporelle détectée.',
  split_aleatoire: {
    resultats: {
      gb: { modele: 'Gradient Boosting', auc: 0.8254, f1: 0.6269, precision: 0.6500, rappel: 0.6050, brier: 0.1392 },
    },
  },
  split_temporel: {
    description: 'Entraîné sur 2013, testé sur 2014',
    n_train_2013: 13529,
    n_test_2014: 19064,
    modules_seulement_2014: ['CCC'],
    resultats: {
      gb: { modele: 'Gradient Boosting', auc: 0.7914, f1: 0.6421, brier: 0.1611 },
    },
  },
  fenetres_alerte: [
    { semaine_max: 4, gradient_boosting: { auc: 0.8254 }, logreg: { auc: 0.8006 }, random_forest: { auc: 0.8136 } },
  ],
  equite: { ecarts_auc_max: { age_band: 0.0837 } },
  explicabilite: {
    top3_raisons_francais: ['Score moyen faible', 'Peu de crédits inscrits', 'Peu de semaines actives'],
    methode: 'SHAP',
  },
}

describe('Modele', () => {
  beforeEach(() => {
    vi.mocked(api.metriquesModele).mockResolvedValue(METRIQUES_EXEMPLE)
  })

  it('affiche l\'avertissement éthique dès le rendu', () => {
    render(<Modele />, { wrapper: MemoryRouter })
    expect(screen.getByText(/outil d'aide à la décision/i)).toBeInTheDocument()
  })

  it('affiche l\'AUC Gradient Boosting quand les métriques sont disponibles', async () => {
    render(<Modele />, { wrapper: MemoryRouter })
    await waitFor(() => {
      const cells = screen.getAllByText('0.8254')
      expect(cells.length).toBeGreaterThanOrEqual(1)
    })
  })
})

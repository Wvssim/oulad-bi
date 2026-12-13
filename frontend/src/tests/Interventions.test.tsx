import { render, screen, waitFor } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import Interventions from '../pages/Interventions'
import { api } from '../api/client'

vi.mock('../api/client', () => ({
  api: {
    interventions: vi.fn(),
    syntheseInterventions: vi.fn(),
    supprimerIntervention: vi.fn(),
  },
  ApiError: class extends Error {
    public status: number
    constructor(status: number, msg: string) {
      super(msg)
      this.status = status
    }
  },
}))

const SYNTHESE_VIDE = {
  total: 0,
  par_statut: { ouverte: 0, en_cours: 0, cloturee: 0 },
  par_resultat_suivi: { non_renseigne: 0 },
}

describe('Interventions', () => {
  beforeEach(() => {
    vi.mocked(api.interventions).mockResolvedValue([])
    vi.mocked(api.syntheseInterventions).mockResolvedValue(SYNTHESE_VIDE)
  })

  it('affiche le panneau de synthèse quand les données sont disponibles', async () => {
    vi.mocked(api.syntheseInterventions).mockResolvedValue({
      total: 3,
      par_statut: { ouverte: 2, en_cours: 1, cloturee: 0 },
      par_resultat_suivi: { joint: 1, non_renseigne: 2 },
    })
    render(<Interventions />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText('3')).toBeInTheDocument()
    })
  })

  it('affiche le badge BadgeResultat dans le tableau quand des interventions existent', async () => {
    vi.mocked(api.interventions).mockResolvedValue([
      {
        id: 1,
        id_etudiant: 42,
        id_module_presentation: 7,
        type: 'mail',
        note: 'Premier contact',
        statut: 'ouverte',
        resultat_suivi: 'joint',
        cree_le: '2026-01-15T10:00:00',
        maj_le: '2026-01-15T10:00:00',
      },
    ])
    render(<Interventions />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText('Joint')).toBeInTheDocument()
    })
  })
})

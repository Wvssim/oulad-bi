import { render, screen, waitFor } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import AtRisk from '../pages/AtRisk'
import { api } from '../api/client'

vi.mock('../api/client', () => ({
  api: {
    etudiants: vi.fn(),
  },
  ApiError: class extends Error {
    public status: number
    constructor(status: number, msg: string) {
      super(msg)
      this.status = status
    }
  },
}))

describe('AtRisk', () => {
  beforeEach(() => {
    vi.mocked(api.etudiants).mockResolvedValue({
      total: 0,
      items: [],
      page: 1,
      taille_page: 50,
    })
  })

  it('affiche le champ seuil et le bouton Appliquer', () => {
    render(<AtRisk />, { wrapper: MemoryRouter })
    expect(screen.getByLabelText('Seuil de risque en pourcentage')).toBeInTheDocument()
    expect(screen.getByText('Appliquer')).toBeInTheDocument()
  })

  it('affiche le bouton Exporter CSV si des inscriptions sont présentes', async () => {
    vi.mocked(api.etudiants).mockResolvedValue({
      total: 1,
      items: [
        {
          id_resultat: 1,
          id_etudiant: 42,
          id_module_presentation: 7,
          code_module: 'AAA',
          code_presentation: '2013J',
          annee: 2013,
          genre: 'M',
          resultat_final: 'Pass',
          nb_tentatives_precedentes: 0,
          credits_etudies: 60,
          risk_score: 0.85,
        },
      ],
      page: 1,
      taille_page: 50,
    })
    render(<AtRisk />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByLabelText('Exporter la liste en CSV')).toBeInTheDocument()
    })
  })
})

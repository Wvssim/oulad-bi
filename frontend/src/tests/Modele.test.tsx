import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import Modele from '../pages/Modele'
import { api } from '../api/client'

vi.mock('../api/client', () => ({
  api: {
    fileAction: vi.fn(),
    fileActionCsvUrl: vi.fn(() => 'http://localhost:8000/file-action/export.csv?seuil=0.7&capacite=50'),
  },
  ApiError: class extends Error {
    public status: number
    constructor(status: number, msg: string) {
      super(msg)
      this.status = status
    }
  },
}))

const FILE_ACTION_EXEMPLE = {
  seuil: 0.7,
  capacite: 50,
  kpis: {
    n_a_risque: 5,
    n_sans_suivi: 3,
    n_avec_suivi: 2,
    couverture_pct: 40.0,
  },
  priorites: [
    {
      id_etudiant: 11391,
      id_module_presentation: 1,
      code_module: 'BBB',
      code_presentation: '2013J',
      risk_score: 0.92,
      raisons: ['Aucune evaluation soumise en semaines 1-4', 'Aucune connexion VLE en 4 semaines'],
      suivi_actif: false,
    },
    {
      id_etudiant: 22222,
      id_module_presentation: 2,
      code_module: 'CCC',
      code_presentation: '2014B',
      risk_score: 0.81,
      raisons: ['Score de 0/100 sur 1 evaluation(s) soumise(s)', '1 tentative anterieure sur ce module (echec ou abandon)'],
      suivi_actif: false,
    },
  ],
  deja_suivis: [
    {
      id_etudiant: 33333,
      id_module_presentation: 3,
      code_module: 'FFF',
      code_presentation: '2014J',
      risk_score: 0.75,
      raisons: ['Score moyen de 32/100 aux evaluations (sem. 1-4)'],
      suivi_actif: true,
    },
  ],
}

describe('Modele (Priorités d\'intervention)', () => {
  beforeEach(() => {
    vi.mocked(api.fileAction).mockResolvedValue(FILE_ACTION_EXEMPLE)
  })

  it('affiche le titre de la page', () => {
    render(<Modele />, { wrapper: MemoryRouter })
    expect(screen.getByText(/priorités d'intervention/i)).toBeInTheDocument()
  })

  it('affiche les KPIs après chargement', async () => {
    render(<Modele />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText('3')).toBeInTheDocument()   // n_sans_suivi
      expect(screen.getByText('40 %')).toBeInTheDocument() // couverture_pct
    })
  })

  it('affiche les raisons spécifiques de chaque étudiant', async () => {
    render(<Modele />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText(/aucune evaluation soumise/i)).toBeInTheDocument()
      expect(screen.getByText(/aucune connexion vle/i)).toBeInTheDocument()
    })
  })

  it('affiche la section deja_suivis', async () => {
    render(<Modele />, { wrapper: MemoryRouter })
    await waitFor(() => {
      expect(screen.getByText(/suivi actif/i)).toBeInTheDocument()
    })
  })

  it('le bouton de seuil modifié appelle api.fileAction avec le nouveau seuil', async () => {
    render(<Modele />, { wrapper: MemoryRouter })
    const bouton50 = screen.getByText(/modéré.*50/i)
    fireEvent.click(bouton50)
    await waitFor(() => {
      expect(vi.mocked(api.fileAction)).toHaveBeenCalledWith(0.5, expect.any(Number))
    })
  })
})

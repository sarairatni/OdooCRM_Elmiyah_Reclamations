# -*- coding: utf-8 -*-
from odoo import models, fields

class ReclamationRefusWizard(models.TransientModel):
    _name = 'reclamation.refus.wizard'
    _description = 'Assistant de refus comptable'
    
    reclamation_id = fields.Many2one(
        'crm.lead',
        string='Réclamation',
        required=True
    )
    
    motif_refus = fields.Text(
        string="Motif du refus",
        required=True,
        help="Expliquez pourquoi vous refusez cette demande"
    )
    
    def action_confirmer_refus(self):
        """Confirmer le refus et renvoyer en cours de traitement"""
        self.ensure_one()
        
        self.reclamation_id.write({
            'reclamation_state': 'en_cours',
            'motif_refus_comptable': self.motif_refus,
        })
        
        # Notification à la commission
        self.reclamation_id.message_post(
            body=f"<p><strong>Refus comptable</strong></p><p>Motif : {self.motif_refus}</p>",
            subject="Demande refusée par le comptable"
        )
        
        return {'type': 'ir.actions.act_window_close'}
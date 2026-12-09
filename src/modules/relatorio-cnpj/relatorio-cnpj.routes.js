import { Router } from 'express'
import { updateData, consultaSimples } from './relatorio-cnpj.controller.js';

const router = Router();

// router.get('/update', updateData);

router.get('/consultasimples/:id?', consultaSimples);

export default router;



        
        
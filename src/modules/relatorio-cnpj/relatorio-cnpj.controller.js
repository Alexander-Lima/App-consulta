import { update } from './relatorio-cnpj.service.js';
import { execFile } from 'child_process';
import { standardJsonError } from '../../utilities/util.js';

async function updateData(req, res) {
    update();
    res.status(201).end();
}

async function consultaSimples(req, res) {
    try {
        if(!req.params.id) {
            return standardJsonError(res, { message: "ID não informado." });
        }

        execFile(
            'C:/Users/Administrator/AppData/Local/Programs/Python/Python313/python.exe',
            [
                'E:/Aplicativos/App-consulta/python/api-simples-nacional/consulta-simples.py',
                'E:/Aplicativos/App-consulta/python/api-simples-nacional/tmp',
                req.params.id
            ],
            (error, stdout, stderr) => {
                if (error) {
                    throw error;
                }

                res.type("application/json").status(200).send(stdout);
            });

    } catch (e) {
        return standardJsonError(res, e);
    }
}

export { updateData, consultaSimples }
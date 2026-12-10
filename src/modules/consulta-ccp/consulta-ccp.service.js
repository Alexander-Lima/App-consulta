import https from 'node:https'
import { getAxiosRetryDefaultConfig, getPromisesArray } from '../../utilities/util.js'
import axios from 'axios'
import axiosRetry from 'axios-retry'
import { getAllJoinCCP, insertSentDuam, setLicensesSent, deleteSentDuam } from './consulta-ccp.respository.js'
import CryptoJS from 'crypto-js'
// import Cache from '../utilities/cache.js'

const axiosInstance = axios.create({ 
    httpsAgent: new https.Agent({ rejectUnauthorized: false })
})

axiosRetry(axiosInstance, getAxiosRetryDefaultConfig());

const baseConfigs = { 
    headers: { 
        "Content-Type" : "application/json", 
        "Cookie": null,
        "X-Auth-Token": null,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36",
        "x-client-id": "sig-frontend",
        "x-request-signature": null,
        "x-timestamp": null
    }
}

async function getCCP(ccpList) {
    // const cache = new Cache();
    // const cachedData = await cache.get("ccp");
    // if(cachedData) {
    //     return cachedData;
    // }

    if(!ccpList) { 
        throw new Error("Falha no Banco de Dados!");
    }

    await getJWT();

    if(!baseConfigs.headers["X-Auth-Token"]) {
        throw new Error("Falha ao gerar JWT!");
    }
    
    const data = await getData(ccpList);
    
    if(!data) { 
        throw new Error("Falha na busca de CCP!");
    }

    data.sort((a, b) => '' + a.nome_empresa.localeCompare(b.nome_empresa));
    
    const responseObject = {
        data: data,
        filters: createFilters(data)
    }

    // await cache.put("ccp", responseObject);
    return responseObject;
}
    
async function getData(itemsList) {
    let results = [];
    const MAX_PROMISES = 20;

    while(itemsList.length > 0) {
        const promisesResult = await getPromisesArray(itemsList, getDataForCnpj, MAX_PROMISES);
        results.push(...promisesResult);
    }  

    return results.filter(item => item);
}

async function getDataForCnpj(item) {
    if(item.status === 0) {
        return null;
    }
    
    item['no_ccp_number'] = !item.ccp_number;
    item['failure'] = true;
    item['duam_sent'] = item.duams ? item.duams : [];
    item['debits'] = [];
    item['cityCodes'] = [];
    
    if(item.no_ccp_number) {
        item.failure = false;
        return item;
    }
    
    generateRequestSignature();

    const respCCP = 
        await axiosInstance
            .post("https://catalao.prodataweb.inf.br/sig/rest/servicoContribuinteController/pesquisarDebitos",
                 { "ccp" : Number(item.ccp_number) },
                 baseConfigs)
            .catch(() => false);

    if(respCCP.data) {
        item.debits = respCCP.data?.listaRetorno;
        item.failure = false;
    }
    
    const respContributor = 
    await axiosInstance
    .post("https://catalao.prodataweb.inf.br/sig/rest/servicoContribuinteController/pesquisarContribuintes", 
        { 
            "cpfCNPJ": item.cnpj,
            "descricaoModuloAtual": "servicosonline" 
        }, 
        baseConfigs)
        .catch(() => false);
        
    item.cityCodes = 
        !respContributor.data ?
            ["<ERRO>"] :
            respContributor.data
                .filter(item => item.inscricao)
                .map(item => item.inscricao);
    
    return item;
}

function generateRequestSignature() {
    const timestamp = Date.now().toString();

    baseConfigs.headers["x-timestamp"] = timestamp;
    baseConfigs.headers["x-request-signature"] = 
        CryptoJS.HmacSHA256("sig-frontend" + "|" + timestamp, "request-prodata-hash-code")
            .toString(CryptoJS.enc.Base64);;
}

async function getJWT() {
    const data = {
        "modulo":"servicosonline",
        "token": process.env.JWT_TOKEN_CCP
    };

    const url = "https://sig.catalao.go.gov.br/sig/rest/loginController/validarLoginParaModuloPublico";

    const resp = await axiosInstance.post(url, data, baseConfigs)
                            .catch((error) => error);

    baseConfigs.headers.Cookie = 
        resp?.headers['set-cookie'] ? resp.headers['set-cookie'].toString() : "";

    baseConfigs.headers['X-Auth-Token'] = resp?.data?.token;
}

function createFilters(data) {
    const filters = {
        status: new Set(),
        city: new Set()
    };

    data.forEach(item => {
        filters.city.add(item.municipio);

        if(item.no_ccp_number) {
            filters.status.add("SEM CCP");

        } else if(item.failure) {
            filters.status.add("FALHA");

        } else if(item.debits.length) {
            filters.status.add("PENDENTES");
            
        } else if(!item.debits.length) {
            filters.status.add(item.licenses_sent ? "ENVIADO" : "SEM PENDÊNCIAS");
        }
    })

    Object.entries(filters).forEach(([key, value]) => filters[key] = Array.from(value));

    return filters;
}

async function getAllService() {
    const ccpList = await getAllJoinCCP();
    return await getCCP(ccpList);
}

async function insertSentDuamService(data) {
    return await insertSentDuam(data);
}

async function setLicenseSentService(id, licenseSent) {
    return await setLicensesSent(id, licenseSent);
}

async function deleteSentDuamService(data) {
    return await deleteSentDuam(data);
}

export { getCCP, getAllService, insertSentDuamService, setLicenseSentService, deleteSentDuamService };

import express, { Request, Response } from 'express';
import dotenv from 'dotenv';
import { requireAuth, AuthenticatedRequest } from './middlewares/auth';

dotenv.config();

const app = express();
app.use(express.json());

// Rota Pública (Health Check)
app.get('/api/health', (req: Request, res: Response) => {
    res.status(200).json({
        status: 'ok',
        timestamp: new Date().toISOString(),
        environment: process.env.NODE_ENV || 'development',
        language: 'TypeScript'
    });
});

// Rota Protegida de Teste (Futura rota de extração)
// Passamos o 'requireAuth' antes da função da rota
app.get('/api/extract', requireAuth, (req: AuthenticatedRequest, res: Response) => {
    res.status(200).json({
        message: 'Authentication successful!',
        info: 'This route will handle SQL and MySQL data extraction in Phase 3 & 4.',
        userId: req.user?.id
    });
});

const PORT = process.env.PORT || 3000;

if (process.env.NODE_ENV !== 'production') {
    app.listen(PORT, () => {
        console.log(`⚡️ [server]: Server running locally on http://localhost:${PORT}`);
    });
}

export default app;
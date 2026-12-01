import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Login from '../../src/pages/Login';

// Credenciais de demonstração fixas no componente (veja python/tests/test_seguranca.py)
const CPF = '12345678900';
const SENHA = '12345678';

function montar() {
  const onLogin = vi.fn();
  const user = userEvent.setup();
  render(<Login onLogin={onLogin} />);
  return {
    onLogin,
    user,
    campoUsuario: screen.getByLabelText(/CPF ou E-mail/i),
    campoSenha: screen.getByLabelText(/senha/i),
    botao: () => screen.getByRole('button', { name: /entrar|entrando/i }),
  };
}

describe('Login', () => {
  it('mostra o formulário e começa com o botão Entrar desabilitado', () => {
    const { botao } = montar();

    expect(screen.getByRole('heading', { name: /acesse sua conta/i })).toBeInTheDocument();
    expect(botao()).toBeDisabled();
  });

  it('exige usuário e senha para habilitar o botão', async () => {
    const { user, campoUsuario, campoSenha, botao } = montar();

    await user.type(campoUsuario, CPF);
    expect(botao()).toBeDisabled();

    await user.type(campoSenha, SENHA);
    expect(botao()).toBeEnabled();
  });

  it('autentica com as credenciais corretas', async () => {
    const { user, onLogin, campoUsuario, campoSenha, botao } = montar();

    await user.type(campoUsuario, CPF);
    await user.type(campoSenha, SENHA);
    await user.click(botao());

    await waitFor(() => expect(onLogin).toHaveBeenCalledTimes(1));
    expect(screen.queryByText(/incorretos/i)).not.toBeInTheDocument();
  });

  it('mostra "Entrando..." e bloqueia o botão enquanto valida', async () => {
    const { user, campoUsuario, campoSenha, botao } = montar();

    await user.type(campoUsuario, CPF);
    await user.type(campoSenha, SENHA);
    await user.click(botao());

    expect(screen.getByRole('button', { name: /entrando/i })).toBeDisabled();
    await waitFor(() => expect(screen.getByRole('button', { name: /entrar/i })).toBeEnabled());
  });

  it('rejeita senha incorreta e exibe a mensagem de erro', async () => {
    const { user, onLogin, campoUsuario, campoSenha, botao } = montar();

    await user.type(campoUsuario, CPF);
    await user.type(campoSenha, 'senha-errada');
    await user.click(botao());

    expect(await screen.findByText(/CPF\/e-mail ou senha incorretos/i)).toBeInTheDocument();
    expect(onLogin).not.toHaveBeenCalled();
  });

  it('rejeita usuário desconhecido', async () => {
    const { user, onLogin, campoUsuario, campoSenha, botao } = montar();

    await user.type(campoUsuario, 'outra.pessoa@seduc.go.gov.br');
    await user.type(campoSenha, SENHA);
    await user.click(botao());

    expect(await screen.findByText(/incorretos/i)).toBeInTheDocument();
    expect(onLogin).not.toHaveBeenCalled();
  });

  it('permite enviar com a tecla Enter', async () => {
    const { user, onLogin, campoUsuario, campoSenha } = montar();

    await user.type(campoUsuario, CPF);
    await user.type(campoSenha, `${SENHA}{Enter}`);

    await waitFor(() => expect(onLogin).toHaveBeenCalledTimes(1));
  });

  it('não ecoa a senha digitada em texto claro (campo do tipo password)', () => {
    const { campoSenha } = montar();
    expect(campoSenha).toHaveAttribute('type', 'password');
  });
});

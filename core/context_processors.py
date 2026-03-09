def user_menu(request):
    if not request.user.is_authenticated:
        return {}
    items = []
    u = request.user
    if u.is_superuser:
        items += [
          {'label':'Plataforma (visão geral)','url':'/dashboard/'},
          {'label':'Eventos','url':'/eventos/'},
          {'label':'Usuários','url':'/usuarios/'},
          {'label':'Financeiro','url':'/financeiro/'},
          {'label':'Relatórios','url':'/relatorios/'},
        ]
    # papeis por evento atual (se usar ?evento=<id> na URL)
    evento_id = request.GET.get('evento')
    if evento_id:
        if user_has_papel(u, evento_id, 'admin'):
            items += [
              {'label':'Meu Evento','url':f'/eventos/{evento_id}/'},
              {'label':'Equipes','url':f'/eventos/{evento_id}/equipes/'},
              {'label':'Artigos','url':f'/eventos/{evento_id}/artigos/'},
              {'label':'Programação','url':f'/eventos/{evento_id}/programacao/'},
              {'label':'Relatórios','url':f'/eventos/{evento_id}/relatorios/'},
              {'label':'Certificados','url':f'/eventos/{evento_id}/certificados/'},
              {'label':'Financeiro','url':f'/eventos/{evento_id}/financeiro/'},
            ]
        if user_has_papel(u, evento_id, 'lider'):
            items += [
              {'label':'Minha Área','url':f'/eventos/{evento_id}/areas/minha/'},
              {'label':'Avaliadores','url':f'/eventos/{evento_id}/areas/minha/avaliadores/'},
              {'label':'Artigos (triagem)','url':f'/eventos/{evento_id}/areas/minha/artigos/'},
              {'label':'Relatórios','url':f'/eventos/{evento_id}/areas/minha/relatorios/'},
            ]
        if user_has_papel(u, evento_id, 'avaliador'):
            items += [
              {'label':'Meus Artigos','url':f'/eventos/{evento_id}/avaliacoes/'},
              {'label':'Histórico','url':f'/eventos/{evento_id}/avaliacoes/historico/'},
            ]
        if user_has_papel(u, evento_id, 'autor'):
            items += [
              {'label':'Editor IA','url':f'/eventos/{evento_id}/autor/editor/'},
              {'label':'Meu Banco de Artigos','url':f'/eventos/{evento_id}/autor/banco/'},
              {'label':'Submeter','url':f'/eventos/{evento_id}/autor/submeter/'},
            ]
        if user_has_papel(u, evento_id, 'participante'):
            items += [
              {'label':'Programação','url':f'/eventos/{evento_id}/programacao/'},
              {'label':'Minhas Inscrições','url':f'/eventos/{evento_id}/inscricoes/'},
              {'label':'Certificados','url':f'/eventos/{evento_id}/certificados/'},
            ]
    return {'USER_MENU': items}
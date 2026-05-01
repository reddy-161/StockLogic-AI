from rag import RAGEngine
rag = RAGEngine()
response = rag.ask('How should reorder point be adjusted for high demand variability in APAC?', top_k=5, region='APAC')

print('\n' + '='*60)
print('QUERY RESULTS')
print('='*60)
print(f'Decision: {response.decision_summary}')
print(f'Confidence: {response.confidence}%')
print(f'Evidence items: {len(response.evidence)}')
for i, ev in enumerate(response.evidence, 1):
    print(f'  [{i}] {ev.category} ({ev.source}) - {ev.confidence}% conf')

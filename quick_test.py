from rag import RAGEngine
import sys
sys.stderr = open('/dev/null', 'w') if hasattr(sys, 'stderr') else None

rag = RAGEngine()
response = rag.ask('How should reorder point be adjusted for high demand variability in APAC?', top_k=5, region='APAC')

with open('query_results.txt', 'w') as f:
    f.write('='*60 + '\n')
    f.write('QUERY RESULTS\n')
    f.write('='*60 + '\n')
    f.write(f'Decision: {response.decision_summary}\n')
    f.write(f'Confidence: {response.confidence}%\n')
    f.write(f'Evidence items: {len(response.evidence)}\n')
    for i, ev in enumerate(response.evidence, 1):
        f.write(f'  [{i}] {ev.category} ({ev.source}) - {ev.confidence}% conf\n')
    f.write('\n')

print("Results saved to query_results.txt")

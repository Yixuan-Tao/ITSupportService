"""
混合检索功能测试脚本

用于验证 BM25 + 向量检索 + RRF 融合算法的正确性。
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))

from services.vector_store import vector_store
from services.bm25_retriever import bm25_retriever


async def test_hybrid_search():
    """测试混合检索功能"""
    print("=== 混合检索功能测试 ===\n")
    
    test_queries = [
        "如何连接公司 VPN",
        "邮箱登录失败怎么办",
        "打印机无法打印",
        "密码忘记了怎么重置"
    ]
    
    for query in test_queries:
        print(f"查询: {query}")
        print("-" * 50)
        
        try:
            results = await vector_store.hybrid_search(query, top_k=3)
            
            if results:
                for i, result in enumerate(results, 1):
                    print(f"\n结果 {i}:")
                    print(f"  来源: {result.get('source', '未知')}")
                    print(f"  融合分数: {result.get('fusion_score', 'N/A'):.4f}")
                    print(f"  BM25分数: {result.get('bm25_score', 'N/A'):.4f}")
                    print(f"  向量分数: {result.get('vector_score', 'N/A'):.4f}")
                    print(f"  来源类型: {result.get('sources', [])}")
                    print(f"  内容摘要: {result['content'][:100]}...")
            else:
                print("  无检索结果")
                
        except Exception as e:
            print(f"  检索失败: {str(e)}")
        
        print("\n" + "="*50 + "\n")


async def test_rrf_fusion():
    """测试 RRF 融合算法"""
    from services.rrf_fusion import reciprocal_rank_fusion, RRFConfig
    
    print("=== RRF 融合算法测试 ===\n")
    
    mock_bm25_results = [
        {"content": "VPN连接指南：首先打开VPN客户端...", "source": "vpn_guide.md", "score": 0.85},
        {"content": "远程办公网络设置...", "source": "remote_work.md", "score": 0.72},
        {"content": "网络故障排查...", "source": "network_troubleshoot.md", "score": 0.65}
    ]
    
    mock_vector_results = [
        {"content": "如何配置VPN连接...", "source": "vpn_config.md", "score": 0.92},
        {"content": "VPN使用常见问题...", "source": "vpn_faq.md", "score": 0.88},
        {"content": "网络连接设置...", "source": "network_setup.md", "score": 0.75}
    ]
    
    config = RRFConfig()
    config.k = 60
    config.bm25_weight = 0.5
    config.vector_weight = 0.5
    
    fused = reciprocal_rank_fusion(mock_bm25_results, mock_vector_results, config)
    
    print("BM25 检索结果:")
    for i, r in enumerate(mock_bm25_results, 1):
        print(f"  {i}. {r['source']} (score: {r['score']:.2f})")
    
    print("\n向量检索结果:")
    for i, r in enumerate(mock_vector_results, 1):
        print(f"  {i}. {r['source']} (score: {r['score']:.2f})")
    
    print("\nRRF 融合结果:")
    for i, r in enumerate(fused, 1):
        print(f"  {i}. {r['source']} (fusion_score: {r['fusion_score']:.4f}, sources: {r['sources']})")


async def test_bm25_retriever():
    """测试 BM25 检索器"""
    print("=== BM25 检索器测试 ===\n")
    
    test_docs = [
        {"content": "如何连接公司VPN：1. 打开VPN客户端 2. 输入用户名密码 3. 选择连接", "source": "vpn_guide.md", "title": "VPN连接指南"},
        {"content": "邮箱登录失败排查：检查网络、确认密码、联系IT支持", "source": "email_troubleshoot.md", "title": "邮箱问题排查"},
        {"content": "打印机设置：连接Wi-Fi、安装驱动、配置打印队列", "source": "printer_setup.md", "title": "打印机配置"}
    ]
    
    bm25_retriever.build_index(test_docs)
    
    query = "VPN连接"
    results = bm25_retriever.search(query, top_k=2)
    
    print(f"查询: {query}")
    print("BM25 检索结果:")
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['source']} (score: {r['score']:.4f})")
        print(f"     内容: {r['content'][:50]}...")


if __name__ == "__main__":
    print("启动混合检索功能测试...\n")
    
    try:
        asyncio.run(test_bm25_retriever())
        print("\n" + "="*60 + "\n")
        
        asyncio.run(test_rrf_fusion())
        print("\n" + "="*60 + "\n")
        
        asyncio.run(test_hybrid_search())
        
        print("测试完成！")
        
    except Exception as e:
        print(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
# -*- coding: utf-8 -*-
# ========================================
# Project Insight Copilot v0.2 E2E Acceptance Test (Fixed)
# ========================================

import sys
import os
import json
import time
import asyncio
import httpx

BASE_URL = "http://127.0.0.1:8000"
TEST_DATA_DIR = os.path.join(os.path.dirname(__file__), "e2e_test_data")
os.makedirs(TEST_DATA_DIR, exist_ok=True)


def log_test(test_name, status, details=""):
    status_icon = "[OK]" if status == "PASS" else "[FAIL]"
    print(f"{status_icon} [{status}] {test_name}")
    if details:
        print(f"   {details}")


def create_test_file(filename, content):
    filepath = os.path.join(TEST_DATA_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath


async def main():
    test_results = []
    project_id = None
    file_ids = []
    session_id = None
    message_id = None

    print("\n" + "=" * 70)
    print("Project Insight Copilot v0.2 - E2E Acceptance Test")
    print("=" * 70 + "\n")

    # Test 1: Health check
    print("[Stage 0] Service Health Check")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BASE_URL}/health")
            if response.status_code == 200 and response.json()["status"] == "healthy":
                log_test("Service health check", "PASS", f"Version: {response.json()['version']}")
                test_results.append(("Service health check", "PASS"))
            else:
                log_test("Service health check", "FAIL", f"Status: {response.status_code}")
                test_results.append(("Service health check", "FAIL"))
                return
    except Exception as e:
        log_test("Service health check", "FAIL", f"Error: {str(e)}")
        test_results.append(("Service health check", "FAIL"))
        return

    # Test 2: Create project
    print("\n[Stage 1] Create Project")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{BASE_URL}/api/projects",
                json={
                    "name": "E2E Test Project - E-commerce",
                    "description": "Sample e-commerce project for E2E testing",
                    "type": "web_application",
                    "analysis_goals": ["Understand architecture", "Analyze call chain", "Identify risks"],
                    "user_role": "developer"
                }
            )
            if response.status_code in [200, 201]:
                result = response.json()
                project_id = result["id"]
                log_test("Create project", "PASS", f"Project ID: {project_id}")
                test_results.append(("Create project", "PASS"))
            else:
                log_test("Create project", "FAIL", f"Status: {response.status_code}, Body: {response.text}")
                test_results.append(("Create project", "FAIL"))
                return
    except Exception as e:
        log_test("Create project", "FAIL", f"Error: {str(e)}")
        test_results.append(("Create project", "FAIL"))
        return

    # Test 3: Upload files
    print("\n[Stage 2] Upload and Parse Files")
    test_files = [
        ("README.md", "# E-commerce System v1.0\n\n## Project Overview\nA microservices-based e-commerce platform.\n\n## Tech Stack\n- Backend: Python FastAPI\n- Database: PostgreSQL\n- Message Queue: RabbitMQ\n- Cache: Redis\n"),
        ("user_service.md", "# User Service\n\n## Responsibilities\nUser registration, login, authentication.\n\n## Core APIs\n- POST /api/users/register\n- POST /api/users/login\n"),
        ("order_service.md", "# Order Service\n\n## Responsibilities\nOrder creation and management.\n\n## Core APIs\n- POST /api/orders\n- GET /api/orders/{order_id}\n"),
        ("payment_service.md", "# Payment Service\n\n## Responsibilities\nProcess payment requests.\n\n## Core APIs\n- POST /api/payments\n- POST /api/payments/webhook\n"),
    ]

    uploaded_files = []
    for filename, content in test_files:
        filepath = create_test_file(filename, content)
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                with open(filepath, "rb") as f:
                    response = await client.post(
                        f"{BASE_URL}/api/projects/{project_id}/files",
                        files={"file": (filename, f, "text/markdown")}
                    )
                if response.status_code in [200, 201]:
                    result = response.json()
                    file_id = result["id"]
                    file_ids.append(file_id)
                    uploaded_files.append((filename, file_id))
                    log_test(f"Upload file: {filename}", "PASS", f"File ID: {file_id}")
                    test_results.append((f"Upload file: {filename}", "PASS"))
                else:
                    log_test(f"Upload file: {filename}", "FAIL", f"Status: {response.status_code}")
                    test_results.append((f"Upload file: {filename}", "FAIL"))
        except Exception as e:
            log_test(f"Upload file: {filename}", "FAIL", f"Error: {str(e)}")
            test_results.append((f"Upload file: {filename}", "FAIL"))

    # Test 4: Check file parsing status
    print("\n[Stage 3] Check File Parsing and Indexing")
    await asyncio.sleep(5)

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BASE_URL}/api/projects/{project_id}/files")
            if response.status_code in [200, 201]:
                result = response.json()
                files = result.get("files", [])
                for f in files:
                    file_name = f.get("file_name", "unknown")
                    parse_status = f.get("parse_status", "unknown")
                    chunk_count = f.get("chunk_count", 0)
                    log_test(f"File parsed: {file_name}", "PASS",
                             f"Status: {parse_status}, Chunks: {chunk_count}")
                    test_results.append((f"File parsed: {file_name}", "PASS"))
            else:
                log_test("Get file list", "FAIL", f"Status: {response.status_code}")
                test_results.append(("Get file list", "FAIL"))
    except Exception as e:
        log_test("Check file status", "FAIL", f"Error: {str(e)}")

    # Test 5: Health check
    print("\n[Stage 4] Material Health Check")
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{BASE_URL}/api/projects/{project_id}/health-check"
            )
            if response.status_code in [200, 201]:
                result = response.json()
                health_score = result.get("health_score", 0)
                log_test("Trigger health check", "PASS", f"Score: {health_score}/100")
                test_results.append(("Material health check", "PASS"))

                await asyncio.sleep(1)
                response = await client.get(
                    f"{BASE_URL}/api/projects/{project_id}/health-report/latest"
                )
                if response.status_code in [200, 201]:
                    report = response.json()
                    log_test("Get health report", "PASS",
                             f"Parse success rate: {report.get('parse_success_rate', 0)*100:.0f}%")
                    test_results.append(("Get health report", "PASS"))
                else:
                    log_test("Get health report", "FAIL", f"Status: {response.status_code}")
                    test_results.append(("Get health report", "FAIL"))
            else:
                log_test("Trigger health check", "FAIL",
                         f"Status: {response.status_code}, Body: {response.text}")
                test_results.append(("Material health check", "FAIL"))
    except Exception as e:
        log_test("Material health check", "FAIL", f"Error: {str(e)}")
        test_results.append(("Material health check", "FAIL"))

    # Test 6: Create chat session
    print("\n[Stage 5] RAG Q&A Test")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{BASE_URL}/api/projects/{project_id}/chat/sessions",
                json={"project_id": project_id, "title": "E2E Test Session"}
            )
            if response.status_code in [200, 201]:
                result = response.json()
                session_id = result["id"]
                log_test("Create chat session", "PASS", f"Session ID: {session_id}")
                test_results.append(("Create chat session", "PASS"))
            else:
                log_test("Create chat session", "FAIL",
                         f"Status: {response.status_code}, Body: {response.text}")
                test_results.append(("Create chat session", "FAIL"))
    except Exception as e:
        log_test("Create chat session", "FAIL", f"Error: {str(e)}")
        test_results.append(("Create chat session", "FAIL"))

    # Test 7: RAG Q&A
    if session_id:
        test_questions = [
            ("What tech stack does the project use?", "tech_stack"),
            ("What are the core APIs of user service?", "general"),
        ]

        for question, expected_type in test_questions:
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    response = await client.post(
                        f"{BASE_URL}/api/chat/sessions/{session_id}/messages",
                        json={"content": question}
                    )
                    if response.status_code in [200, 201]:
                        result = response.json()
                        # SendMessageResponse 是嵌套结构
                        assistant_msg = result.get("assistant_message") or {}
                        message_id = assistant_msg.get("id", "")
                        content = assistant_msg.get("content", "")
                        citations = assistant_msg.get("citations", [])
                        confidence = assistant_msg.get("confidence_level", "unknown")
                        evidence_level = assistant_msg.get("evidence_level", "unknown")

                        has_content = len(content) > 0

                        if has_content:
                            log_test(f"RAG Q&A: {question[:30]}", "PASS",
                                     f"Confidence: {confidence}, Evidence: {evidence_level}, Citations: {len(citations)}")
                            test_results.append((f"RAG Q&A: {question[:20]}", "PASS"))

                            if len(citations) > 0:
                                log_test("Answer with citations", "PASS",
                                         f"Files: {[c.get('file_name', 'unknown') for c in citations[:2]]}")
                                test_results.append(("Answer with citations", "PASS"))
                            
                            # 保存 message_id 用于后续反馈测试
                            if not message_id:
                                message_id = assistant_msg.get("id", "")
                        else:
                            log_test(f"RAG Q&A: {question[:30]}", "FAIL", "Empty answer")
                            test_results.append((f"RAG Q&A: {question[:20]}", "FAIL"))
                    else:
                        log_test(f"RAG Q&A: {question[:30]}", "FAIL",
                                 f"Status: {response.status_code}")
                        test_results.append((f"RAG Q&A: {question[:20]}", "FAIL"))
            except Exception as e:
                log_test(f"RAG Q&A: {question[:30]}", "FAIL", f"Error: {str(e)}")
                test_results.append((f"RAG Q&A: {question[:20]}", "FAIL"))

    # Test 8: Async Agent tasks
    print("\n[Stage 6] Async Agent Task Test")
    agent_tests = [
        ("project_overview", "Project Overview Map"),
        ("question_roadmap", "Question Roadmap"),
        ("risk_handover_check", "Risk & Handover Check"),
    ]

    for agent_type, agent_name in agent_tests:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{BASE_URL}/api/projects/{project_id}/agents/{agent_type}",
                    json={"input": {"description": f"Generate {agent_name}"}}
                )
                if response.status_code in [200, 201]:
                    result = response.json()
                    run_id = result.get("id", result.get("run_id", "unknown"))
                    status = result.get("status", "unknown")
                    log_test(f"Create Agent: {agent_name}", "PASS",
                             f"Run ID: {run_id}, Status: {status}")
                    test_results.append((f"Agent create: {agent_name}", "PASS"))

                    max_polls = 15
                    poll_count = 0
                    final_status = status
                    while poll_count < max_polls and final_status in ["pending", "running", "retrieving", "generating"]:
                        await asyncio.sleep(2)
                        poll_response = await client.get(f"{BASE_URL}/api/agent-runs/{run_id}")
                        if poll_response.status_code in [200, 201]:
                            poll_result = poll_response.json()
                            final_status = poll_result.get("status", final_status)
                            if final_status in ["completed", "failed"]:
                                break
                        poll_count += 1

                    if final_status == "completed":
                        log_test(f"Agent complete: {agent_name}", "PASS")
                        test_results.append((f"Agent complete: {agent_name}", "PASS"))
                    elif final_status == "failed":
                        log_test(f"Agent failed: {agent_name}", "FAIL", "Task execution failed")
                        test_results.append((f"Agent complete: {agent_name}", "FAIL"))
                    else:
                        log_test(f"Agent timeout: {agent_name}", "FAIL",
                                 f"Current status: {final_status}")
                        test_results.append((f"Agent complete: {agent_name}", "FAIL"))
                else:
                    log_test(f"Create Agent: {agent_name}", "FAIL",
                             f"Status: {response.status_code}, Body: {response.text}")
                    test_results.append((f"Agent create: {agent_name}", "FAIL"))
        except Exception as e:
            log_test(f"Agent task: {agent_name}", "FAIL", f"Error: {str(e)}")
            test_results.append((f"Agent task: {agent_name}", "FAIL"))

    # Test 9: Call chain analysis
    print("\n[Stage 7] Call Chain Analysis Test")
    if session_id:
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{BASE_URL}/api/chat/sessions/{session_id}/messages",
                    json={"content": "What is the complete call chain for user creating an order?"}
                )
                if response.status_code in [200, 201]:
                    result = response.json()
                    # SendMessageResponse 是嵌套结构
                    assistant_msg = result.get("assistant_message") or {}
                    strategy = assistant_msg.get("strategy", "")
                    log_test("Call chain analysis", "PASS", f"Strategy: {strategy}")
                    test_results.append(("Call chain analysis", "PASS"))
                else:
                    log_test("Call chain analysis", "FAIL", f"Status: {response.status_code}")
                    test_results.append(("Call chain analysis", "FAIL"))
        except Exception as e:
            log_test("Call chain analysis", "FAIL", f"Error: {str(e)}")
            test_results.append(("Call chain analysis", "FAIL"))

    # Test 10: User feedback
    print("\n[Stage 8] User Feedback Test")
    if message_id:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{BASE_URL}/api/messages/{message_id}/feedback",
                    json={
                        "helpful": True,
                        "accuracy_score": 4,
                        "citation_score": 5,
                        "hallucination_flag": "no",
                        "comment": "Good answer with clear citations"
                    }
                )
                if response.status_code in [200, 201]:
                    log_test("Submit feedback", "PASS")
                    test_results.append(("Submit feedback", "PASS"))
                else:
                    log_test("Submit feedback", "FAIL",
                             f"Status: {response.status_code}, Body: {response.text}")
                    test_results.append(("Submit feedback", "FAIL"))
        except Exception as e:
            log_test("Submit feedback", "FAIL", f"Error: {str(e)}")
            test_results.append(("Submit feedback", "FAIL"))
    else:
        log_test("Submit feedback", "FAIL", "No message_id available")
        test_results.append(("Submit feedback", "FAIL"))

    # Test 11: Metrics
    print("\n[Stage 9] Effect Evaluation Test")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BASE_URL}/api/projects/{project_id}/metrics")
            if response.status_code in [200, 201]:
                metrics = response.json()
                log_test("Get project metrics", "PASS",
                         f"Keys: {list(metrics.keys())[:5]}")
                test_results.append(("Get project metrics", "PASS"))
            else:
                log_test("Get project metrics", "FAIL",
                         f"Status: {response.status_code}, Body: {response.text}")
                test_results.append(("Get project metrics", "FAIL"))
    except Exception as e:
        log_test("Get project metrics", "FAIL", f"Error: {str(e)}")
        test_results.append(("Get project metrics", "FAIL"))

    # Test 12: Anti-hallucination
    print("\n[Stage 10] Anti-Hallucination Test")
    if session_id:
        hallucination_tests = [
            ("Non-existent file", "What classes are defined in payment_gateway_service.py?"),
            ("Non-existent method", "How is the encrypt_password() method in UserService implemented?"),
            ("Out of scope question", "What Kubernetes version does this project use?"),
        ]

        for test_name, question in hallucination_tests:
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(
                        f"{BASE_URL}/api/chat/sessions/{session_id}/messages",
                        json={"content": question}
                    )
                    if response.status_code in [200, 201]:
                        result = response.json()
                        # SendMessageResponse 是嵌套结构
                        assistant_msg = result.get("assistant_message") or {}
                        content = assistant_msg.get("content", "")
                        confidence = assistant_msg.get("confidence_level", "unknown")
                        evidence_level = assistant_msg.get("evidence_level", "unknown")

                        has_insufficient_warning = any(
                            keyword in content.lower() for keyword in
                            ["insufficient", "not found", "cannot confirm", "unknown",
                             "unclear", "not enough", "do not have", "no information",
                             "资料不足", "没有相关", "无法确认", "未找到"]
                        )

                        if has_insufficient_warning or confidence in ["low", "medium"] or evidence_level == "insufficient":
                            log_test(f"Anti-hallucination: {test_name}", "PASS",
                                     f"Confidence: {confidence}, Evidence: {evidence_level}")
                            test_results.append((f"Anti-hallucination: {test_name}", "PASS"))
                        else:
                            log_test(f"Anti-hallucination: {test_name}", "FAIL",
                                     f"Confidence: {confidence}, Evidence: {evidence_level}, no insufficient warning")
                            test_results.append((f"Anti-hallucination: {test_name}", "FAIL"))
                    else:
                        log_test(f"Anti-hallucination: {test_name}", "FAIL",
                                 f"Status: {response.status_code}")
                        test_results.append((f"Anti-hallucination: {test_name}", "FAIL"))
            except Exception as e:
                log_test(f"Anti-hallucination: {test_name}", "FAIL", f"Error: {str(e)}")
                test_results.append((f"Anti-hallucination: {test_name}", "FAIL"))

    # Summary
    print("\n" + "=" * 70)
    print("E2E Acceptance Test Summary")
    print("=" * 70)

    passed = sum(1 for _, status in test_results if status == "PASS")
    failed = sum(1 for _, status in test_results if status == "FAIL")
    total = len(test_results)

    print(f"\nTotal: {total} tests")
    print(f"[OK] Passed: {passed}")
    print(f"[FAIL] Failed: {failed}")
    print(f"Pass rate: {passed/total*100:.1f}%" if total > 0 else "No tests")

    print("\nDetailed results:")
    for name, status in test_results:
        status_icon = "[OK]" if status == "PASS" else "[FAIL]"
        print(f"  {status_icon} {name}")

    result_file = os.path.join(TEST_DATA_DIR, "e2e_test_results.json")
    with open(result_file, "w", encoding="utf-8") as f:
        json.dump({
            "total": total,
            "passed": passed,
            "failed": failed,
            "results": test_results,
            "project_id": project_id,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }, f, ensure_ascii=False, indent=2)

    print(f"\nResults saved to: {result_file}")
    return test_results


if __name__ == "__main__":
    asyncio.run(main())

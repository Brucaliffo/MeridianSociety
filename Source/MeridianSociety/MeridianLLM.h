#pragma once
#include "CoreMinimal.h"
#include "HAL/Runnable.h"
#include "HAL/ThreadSafeBool.h"
#include "Containers/Queue.h"
#include <atomic>

/**
 * Client for one local llama.cpp server (llama-server.exe), run as a separate process bound to 127.0.0.1.
 * Everything that can wait (process launch, health polling, HTTP streaming over a localhost socket) happens on
 * one worker thread; the game thread only submits requests and drains events, so inference never blocks it.
 * Two priorities: Urgent requests always go first, and a running Prefetch request is aborted (connection closed,
 * which stops generation in the server) as soon as an Urgent one is queued.
 */
enum class ELLMPriority : uint8 { Urgent = 0, Prefetch = 1 };
enum class ELLMState : uint8 { Disabled, Loading, Ready, Error };

struct FLLMServerConfig
{
    FString Exe, Model, ModelId, ModelLabel, Extra, LogFile, PidFile;
    int32 Port = 8089, Ctx = 8192, Parallel = 2, GpuLayers = 99;
    float TimeoutSeconds = 20.f;
};

struct FLLMRequest
{
    int32 Id = 0;
    ELLMPriority Priority = ELLMPriority::Urgent;
    FString System, User;
    int32 MaxTokens = 120, TopK = 20, Seed = 1905;
    float PresencePenalty = 0.f;
    float Temperature = 0.6f, TopP = 0.85f;
    TMap<FString, double> Sampling;  // extra llama.cpp sampling fields (min_p, repeat_penalty, frequency_penalty, dry_multiplier...)
    FString JsonSchema;              // when set, output constrained to this JSON schema (llama.cpp grammar)
    double EnqueueTime = 0.0;
};

enum class ELLMEventType : uint8 { Delta, Done };

struct FLLMEvent
{
    ELLMEventType Type = ELLMEventType::Delta;
    int32 Id = 0;
    FString Text;
    bool bOk = false, bCancelled = false;
    FString Error;
    double QueueMs = 0, TtftMs = -1, TotalMs = 0, PromptMs = 0, GenMs = 0, TokPerSec = 0;
    int32 PromptTokens = 0, CachedTokens = 0, Tokens = 0;
};

class MERIDIANSOCIETY_API FMeridianLLM : public FRunnable
{
public:
    FMeridianLLM();
    virtual ~FMeridianLLM() override;

    /** Starts (or restarts with another model) the server; returns immediately. Empty Model = no server (Disabled). */
    void Start(const FLLMServerConfig& Config);
    void Shutdown();

    int32 Submit(FLLMRequest Request);
    void Cancel(int32 Id);
    bool Poll(FLLMEvent& Out) { return Events.Dequeue(Out); }

    ELLMState GetState() const { return static_cast<ELLMState>(State.load()); }
    FString StateText() const;
    FString ModelLabel() const;
    int32 Queued(ELLMPriority P) const;
    int32 ActiveId() const { return Active.load(); }
    bool ActiveIsPrefetch() const { return bActivePrefetch.load(); }
    uint32 ServerPid() const { return Pid.load(); }
    double LoadSeconds() const { return LoadTime.load(); }
    int32 Completed() const { return CompletedCount.load(); }

    virtual uint32 Run() override;
    virtual void Stop() override { bStopping = true; }

private:
    void LaunchServer();
    void KillServer();
    void KillStale();
    void PollHealth();
    bool PopNext(FLLMRequest& Out);
    bool HasUrgent() const;
    void Execute(const FLLMRequest& R);
    void SetState(ELLMState S, const FString& Message);

    FRunnableThread* Thread = nullptr;
    FEvent* Wake = nullptr;
    mutable FCriticalSection Lock;
    TArray<FLLMRequest> Urgent, Prefetch;
    TQueue<FLLMEvent, EQueueMode::Mpsc> Events;
    FLLMServerConfig Config, NextConfig;
    FString Message;
    FProcHandle Proc;
    double LaunchTime = 0.0;
    int32 NextId = 0;
    std::atomic<uint8> State{ 0 };
    std::atomic<int32> Active{ 0 }, CancelId{ 0 }, CompletedCount{ 0 };
    std::atomic<uint32> Pid{ 0 };
    std::atomic<double> LoadTime{ 0.0 };
    std::atomic<bool> bActivePrefetch{ false }, bRestart{ false };
    FThreadSafeBool bStopping = false;
};

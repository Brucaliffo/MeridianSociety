#include "MeridianAITypes.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Policies/PrettyJsonPrintPolicy.h"

namespace MeridianJson
{
    TSharedPtr<FJsonObject> Parse(const FString& Text)
    {
        TSharedPtr<FJsonObject> Out;
        const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Text);
        if (!FJsonSerializer::Deserialize(Reader, Out)) return nullptr;
        return Out;
    }

    TSharedPtr<FJsonObject> Load(const FString& Path)
    {
        // Explicit UTF-8: the data files are edited by hand and carry accented Italian text.
        TArray<uint8> Bytes;
        if (!FFileHelper::LoadFileToArray(Bytes, *Path)) return nullptr;
        int32 Skip = (Bytes.Num() >= 3 && Bytes[0] == 0xEF && Bytes[1] == 0xBB && Bytes[2] == 0xBF) ? 3 : 0;
        const FUTF8ToTCHAR Conv(reinterpret_cast<const ANSICHAR*>(Bytes.GetData() + Skip), Bytes.Num() - Skip);
        return Parse(FString(Conv.Length(), Conv.Get()));
    }

    FString Write(const TSharedRef<FJsonObject>& Obj, bool bPretty)
    {
        FString Out;
        if (bPretty)
        {
            const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> W = TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Out);
            FJsonSerializer::Serialize(Obj, W);
        }
        else
        {
            const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> W = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
            FJsonSerializer::Serialize(Obj, W);
        }
        return Out;
    }

    bool Save(const TSharedRef<FJsonObject>& Obj, const FString& Path)
    {
        return FFileHelper::SaveStringToFile(Write(Obj, true), *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }

    FString Str(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, const FString& Default)
    {
        FString V;
        return (O.IsValid() && O->TryGetStringField(Key, V)) ? V : Default;
    }

    double Num(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, double Default)
    {
        double V = 0;
        return (O.IsValid() && O->TryGetNumberField(Key, V)) ? V : Default;
    }

    bool Bool(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, bool Default)
    {
        bool V = false;
        return (O.IsValid() && O->TryGetBoolField(Key, V)) ? V : Default;
    }

    TArray<FString> Strings(const TSharedPtr<FJsonObject>& O, const TCHAR* Key)
    {
        TArray<FString> Out;
        const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
        if (O.IsValid() && O->TryGetArrayField(Key, A))
            for (const TSharedPtr<FJsonValue>& V : *A) Out.Add(V->AsString());
        return Out;
    }

    FVector Vec(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, const FVector& Default)
    {
        const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
        if (!O.IsValid() || !O->TryGetArrayField(Key, A) || A->Num() < 2) return Default;
        return FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), A->Num() > 2 ? (*A)[2]->AsNumber() : 0.0);
    }

    TArray<TSharedPtr<FJsonObject>> Objects(const TSharedPtr<FJsonObject>& O, const TCHAR* Key)
    {
        TArray<TSharedPtr<FJsonObject>> Out;
        const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
        if (O.IsValid() && O->TryGetArrayField(Key, A))
            for (const TSharedPtr<FJsonValue>& V : *A) if (V->Type == EJson::Object) Out.Add(V->AsObject());
        return Out;
    }

    TArray<TSharedPtr<FJsonValue>> StringValues(const TArray<FString>& In)
    {
        TArray<TSharedPtr<FJsonValue>> Out;
        for (const FString& S : In) Out.Add(MakeShared<FJsonValueString>(S));
        return Out;
    }
}

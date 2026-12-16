.class public Ledu/sustech/securityclass/data/LoginDataSource;
.super Ljava/lang/Object;
.source "LoginDataSource.java"


# direct methods
.method public constructor <init>()V
    .registers 1

    .line 10
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public login(Ljava/lang/String;Ljava/lang/String;)Ledu/sustech/securityclass/data/Result;
    .registers 7
    .param p1, "username"    # Ljava/lang/String;
    .param p2, "password"    # Ljava/lang/String;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ")",
            "Ledu/sustech/securityclass/data/Result<",
            "Ledu/sustech/securityclass/data/model/LoggedInUser;",
            ">;"
        }
    .end annotation

    .line 16
    :try_start_0
    const-string v0, "LoginDataSource"

    invoke-static {v0, p1}, Landroid/util/Log;->d(Ljava/lang/String;Ljava/lang/String;)I

    const-string v0, "LoginDataSource"

    invoke-static {v0, p2}, Landroid/util/Log;->d(Ljava/lang/String;Ljava/lang/String;)I

    new-instance v0, Ledu/sustech/securityclass/data/model/LoggedInUser;

    .line 18
    invoke-static {}, Ljava/util/UUID;->randomUUID()Ljava/util/UUID;

    move-result-object v1

    invoke-virtual {v1}, Ljava/util/UUID;->toString()Ljava/lang/String;

    move-result-object v1

    const-string v2, "Jane Doe"

    invoke-direct {v0, v1, v2}, Ledu/sustech/securityclass/data/model/LoggedInUser;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    .line 20
    .local v0, "fakeUser":Ledu/sustech/securityclass/data/model/LoggedInUser;
    new-instance v1, Ledu/sustech/securityclass/data/Result$Success;

    invoke-direct {v1, v0}, Ledu/sustech/securityclass/data/Result$Success;-><init>(Ljava/lang/Object;)V
    :try_end_1e
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_1e} :catch_1f

    return-object v1

    .line 21
    .end local v0    # "fakeUser":Ledu/sustech/securityclass/data/model/LoggedInUser;
    :catch_1f
    move-exception v0

    .line 22
    .local v0, "e":Ljava/lang/Exception;
    new-instance v1, Ledu/sustech/securityclass/data/Result$Error;

    new-instance v2, Ljava/io/IOException;

    const-string v3, "Error logging in"

    invoke-direct {v2, v3, v0}, Ljava/io/IOException;-><init>(Ljava/lang/String;Ljava/lang/Throwable;)V

    invoke-direct {v1, v2}, Ledu/sustech/securityclass/data/Result$Error;-><init>(Ljava/lang/Exception;)V

    return-object v1
.end method

.method public logout()V
    .registers 1

    .line 28
    return-void
.end method

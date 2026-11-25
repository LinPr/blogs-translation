# gRPC 实战：用 Java 微服务串起四种 API 类型

> 原文标题：gRPC in action – Example using Java microservices
> 原文链接：https://www.cncf.io/blog/2021/08/04/grpc-in-action-example-using-java-microservices/
> 发布日期：2021-08-04
> 原文作者：Nikhil Mohan

---

## 核心要点

- 用一个 Movie Finder 示例，四个 Java 微服务分别承载 gRPC 的四种 API 类型：unary（MovieController）、server streaming（MovieStore）、client streaming（Recommender）、bidirectional streaming（UserPreferences）。
- 服务端口约定为 50051（MovieController）、50052（MovieStore）、50053（UserPreferences）、50054（Recommender），全部通过 `ManagedChannelBuilder.forAddress("localhost", port)` 建连。
- 接口契约用 Protocol Buffers 定义：`service` 描述 RPC，`message` 描述请求/响应，Gradle 的 `com.google.protobuf` 插件负责跑 `generateProto` 生成 Java 代码。
- 每个服务实现都继承 `<Service>Grpc.<Service>ImplBase`，用 `StreamObserver` 的 `onNext()` / `onError()` / `onCompleted()` 收发消息。
- 同步调用用 `newBlockingStub()`，异步流式调用用 `newStub()`；示例用 `CountDownLatch` 等待异步流完成，超时设 3 秒。
- 示例里 `usePlaintext()` 关掉了 TLS 校验，仅为跑通；生产环境必须在 channel 上配置 TLS。

## 导读

这篇是 gRPC 的动手向导览：用四个 Java 微服务拼出一个电影推荐应用，把 gRPC 支持的四种 API 类型各用一遍，顺带展示 proto 定义、Gradle 代码生成、server/client 两端怎么写。它不追求业务逻辑完整（持久化、UI 都省了），重点在于让你看清「一个 unary 入口如何扇出到三种流式调用」这件事在代码里长什么样。读完你会有可直接对照的 `build.gradle`、四份 `.proto`、五个实现类，以及上线前必须替换掉的示例级配置清单。

---

本文中，我们会实现一个基于 Java 的微服务方案，以 gRPC 作为集成技术。这个方案是一个 Movie Finder 应用：根据用户输入的 genre（类型）提供个性化的电影推荐。应用收到请求后拉取按 genre 分类的电影列表，再与用户偏好做匹配，最后交给推荐引擎，把推荐的电影返回给用户。方案一共要构建四个微服务，微服务之间的所有交互都走 gRPC。由于本文重点是 gRPC，我们不会在业务逻辑、数据持久化或客户端 UI 上花力气。

不过，我们会用这个用例把 gRPC 支持的四种 API 类型都演示一遍：

- Unary（一元调用）
- Server streaming（服务端流）
- Client streaming（客户端流）
- Bidirectional streaming（双向流）

**方案视图**

每个微服务都会运行独立的 gRPC server。这是一个设计选择。一般推荐的做法是：为每个微服务准备专用 server，放在负载均衡器后面。

**Movie controller** —— 对外服务，发布 API 供客户端 / UI 与应用交互

**Movie store** —— 持有电影记录的数据库。可以把它想象成 omdb.org 那样的东西

**User Preferences** —— 跟踪用户行为。为简化起见，可以认为它记录了用户已看过、想看、不想看的所有电影

**Recommender** —— 承载全部电影推荐逻辑的组件

**项目搭建**

为简化起见，所有服务都放在一个 Java 项目里开发。构建工具用 Gradle，编辑器我用的是 IntelliJ IDEA。

**前置条件**

- Java 1.8 或以上
- Gradle
- IntelliJ Idea

项目创建好之后，第一步是在 *build.gradle* 里配置项目依赖。这些细节可以参考 gRPC Java 文档。构建依赖和 protobuf 代码生成插件应按文中所述配置。这里用到的 `build.gradle` 快照如下。

```
plugins {
    id 'java'
    id 'com.google.protobuf' version '0.8.14'
    id 'idea'
}
group 'com.nikhilm'
version '1.0-SNAPSHOT'
repositories {
    mavenCentral()
}
protobuf {
    protoc {
        artifact = "com.google.protobuf:protoc:3.12.0"
    }
    plugins {
        grpc {
            artifact = 'io.grpc:protoc-gen-grpc-java:1.34.1'
        }
    }
    generateProtoTasks {
        all()*.plugins {
            grpc {}
        }
    }
}
dependencies {
    implementation 'io.grpc:grpc-netty-shaded:1.34.1'
    implementation 'io.grpc:grpc-protobuf:1.34.1'
    implementation 'io.grpc:grpc-stub:1.34.1'
    compileOnly 'org.apache.tomcat:annotations-api:6.0.53'              
 
    testCompile group: 'junit', name: 'junit', version: '4.12'
}
```

**Protocol Buffers**

每个服务的 RPC 定义所构成的接口契约，用 Protocol Buffers 描述，每个微服务各有一个 `.proto` 文件。在 *src/main* 下建一个名为 `proto` 的目录，然后按下面的结构创建对应的包。

Protocol Buffers 里用 *service* 构造表示 RPC 定义，请求和响应数据用 *message* 构造表示。protobuf 支持的数据类型以及定义时需要遵循的规则与约定太多，本文无法展开。想深入了解 Protocol Buffers，请访问 https://developers.google.com/protocol-buffers 。

#### ***common.proto***

在不同 proto 定义里复用的 message 类型 Genre 和 Movie 集中放在 common.proto，并由其它定义 import。

```
syntax = "proto3";
package common;
option java_package = "com.proto.common";
option java_multiple_files = true;
 
enum Genre {
  COMEDY = 0;
  ACTION = 1;
  THRILLER = 2;
  DRAMA = 3;
}
message Movie {
  string title = 1;
  float rating = 2;
  Genre genre = 3;
  string description = 4;
}
```

#### ***moviecontroller.proto***

`getMovie()` 服务的 unary 服务定义写在这里。

```
syntax = "proto3";
package moviecontroller;
import "common/common.proto";
option java_package = "com.proto.moviecontroller";
option java_multiple_files = true;
 
message MovieRequest {
  string userid = 1;
  common.Genre genre = 2;
}
message MovieResponse {
  common.Movie movie = 1;
}
service MovieControllerService {
  // unary rpc call to retrieve a movie
  rpc getMovie(MovieRequest) returns (MovieResponse) {};
}
```

#### ***moviestore.proto***

拉取电影流作为响应的 server streaming rpc 调用定义在这里。为简洁起见省略了开头几行 package import。请参考上面的 *moviecontroller.proto*，并在所有 `.proto` 文件里照此补上。

```
message MovieStoreRequest {
  common.Genre genre = 1;
}
message MovieStoreResponse {
  common.Movie movie = 1;
}
service MovieStoreService {
  // server streaming rpc call to receive a stream of movies
rpc getMovies(MovieStoreRequest) returns (stream MovieStoreResponse) {};
}
```

#### ***recommender.proto***

返回推荐电影的 client streaming rpc 调用定义在这里。

```
message RecommenderRequest {
  string userid = 1;
  common.Movie movie = 2;
}
message RecommenderResponse {
  common.Movie movie = 1;
}
service RecommenderService {
  // client streaming request that receives a stream of movies and recommends one
rpc getRecommendedMovie(stream RecommenderRequest) returns (RecommenderResponse) {};
}
```

#### ***userpreferences.proto***

双向流调用定义在这里：接收电影流作为输入，与用户偏好匹配，再以电影流回应。

```
message UserPreferencesRequest {
  string userid = 1;
  common.Movie movie = 2;
}
message UserPreferencesResponse {
  common.Movie movie = 1;
}
service UserPreferencesService {
  // Bidirectional streaming rpc call to receive a stream of movies shortlisted based on user preferences
  rpc getShortlistedMovies(stream UserPreferencesRequest) returns (stream UserPreferencesResponse) {};
}
```

**用 Gradle 生成代码**

下一步是生成必要的 gRPC 代码，好让我们开始写 server 和 client。在 IntelliJ IDEA 的 Gradle 工具栏（*Tasks->Other*）里运行 ***generateProto*** 命令。这一步完成后，所有 gRPC 生成的代码都会出现在项目目录里。

**Java 开发中 gRPC 的关键概念**

在进入 server 端和 client 端开发之前，先过一遍 Java 下 gRPC 开发的一些重要概念会很有帮助。

**Channel** —— gRPC channel 提供了到指定 host 和 port 上某个 gRPC server 的连接。channel 用来创建 client stub。同一个 channel 可以连接同一个 gRPC server 上运行的多个服务。

**Client stub** —— gRPC 支持两种 client stub：阻塞/同步 stub 与异步 stub。*newBlockingStub()* 用于发起阻塞调用，*newStub()* 用于非阻塞调用。本示例中两种方式都会用到。

**StreamObserver** —— 服务实现和客户端都通过 StreamObserver 的 `onNext()`、`onError()`、`onCompleted()` 方法来接收和发布消息。所有服务实现都继承 *<service name>Grpc.<service name>ImplBase* 类，这些类提供了可重写的方法签名。下面的小节会看到所有这些细节。

> 💡 **译注**：为什么流式调用必须换成 `StreamObserver`？因为 gRPC 的 Java stub 是把一次 RPC 映射成一个方法调用的，unary 调用天然能「调完拿返回值」；而流式调用的消息是陆续到达的，方法必须在消息还没发完时就返回，所以接口形状变成「你给我一个 observer，我往里塞消息」。这也是为什么阻塞 stub 在 streaming 方法上只能退化成 `Iterator`，双向流甚至根本没有阻塞版本。理解这一点，就不会纠结「为什么不能直接 return 一个 List」。

gRPC 会自动生成必要的 builder 类，从而把开发者从样板代码中解放出来。

**实现 gRPC server**

现在我们对 gRPC 生成的代码有了不错的理解，可以开始开发服务了。第一步是把 gRPC server 装配起来并启动。

这里把 MovieController 的 gRPC server 配置为在 50051 端口启动。

***MovieControllerServer.java***

```
public class MovieControllerServer {
    public static final int MOVIE_CONTROLLER_SERVICE_PORT = 50051;
    public static void main(String[] args) 
            throws IOException, InterruptedException {
        Server server =     
          ServerBuilder.forPort(MOVIE_CONTROLLER_SERVICE_PORT)
                .addService(new MovieControllerServiceImpl())
                .build();
        server.start();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            server.shutdown();
            System.out.println("Successfully stopped the server");
        }));
        server.awaitTermination();
    }
}
```

**MovieControllerServiceImpl** 类提供了这个微服务的服务实现。它承载着与其它所有服务集成的逻辑，是关键类，我们留到后面再细讲。因此先开发另外三个服务。

据此，用上面的代码补完另外三个服务——Movie Store、User Preferences 和 Recommender——的 server 启动代码。务必为每个服务指定唯一的端口号。下一步是实现这些服务，并在对应 gRPC server 的 *addService()* 里配置好。

**实现服务**

**MovieStoreServiceImpl.java** —— 所有 gRPC 服务实现类都会继承 gRPC 生成的基类（*\*ServerImplBase*），由此获得待实现服务方法的方法签名。如我们所见，这是一个 server streaming 实现。

通过调用 *StreamObserver<MovieStoreResponse> responseObserver* 的 *onNext()* 来发布电影响应流。由于没有用任何后端来保存电影详情，示例数据直接手写在服务类里。最后调用 *onCompleted()* 结束这个流。

```
public class MovieStoreServiceImpl extends
       MovieStoreServiceGrpc.MovieStoreServiceImplBase {
    @Override
    public void getMovies(MovieStoreRequest request,
                          StreamObserver<MovieStoreResponse> 
                            responseObserver) {
        List<Movie> movies = Arrays.asList(Movie.newBuilder()
                        .setTitle("No country for old men")
                        .setDescription("Western crime thriller")
                        .setRating(8.1f).setGenre(Genre.ACTION)
                        .build(),
                Movie.newBuilder().setTitle("Bourne Ultimatum")
                        .setDescription("Action thriller")
                        .setRating(8.0f).setGenre(Genre.ACTION)
                        .build(),
                Movie.newBuilder().setTitle("The taxi driver")
                        .setDescription("Psychological thriller")
                        .setRating(8.2f).setGenre(Genre.THRILLER)
                        .build(),
                Movie.newBuilder().setTitle("The Hangover")
                        .setDescription("Hilarious ride")
                        .setRating(7.7f).setGenre(Genre.COMEDY)
                        .build(),
                Movie.newBuilder().setTitle("Raiders of the Lost Arc")
               .setDescription("Expedition in search of the lost arc")
                        .setRating(8.4f)
                        .setGenre(Genre.ACTION).build(),
                Movie.newBuilder().setTitle("Cast Away")
                        .setDescription("survival story")
                        .setRating(7.8f).setGenre(Genre.DRAMA)
                        .build(),
                Movie.newBuilder().setTitle("Gladiator")
                        .setDescription("Period drama")
                       .setRating(8.5f).setGenre(Genre.DRAMA).build(),
                Movie.newBuilder().setTitle("Jaws")
                        .setDescription("Shark thrills")
                        .setRating(8.0f)
                        .setGenre(Genre.THRILLER).build(),
                Movie.newBuilder().setTitle("Inception")
                        .setDescription("Sci fi action")
                        .setRating(8.8f).setGenre(Genre.ACTION)
                        .build());
        movies.stream()
                .filter(movie ->       
                    movie.getGenre().equals(request.getGenre()))
                      .collect(Collectors.toList())
                      .forEach(movie -> {
                           responseObserver.onNext(MovieStoreResponse
                            .newBuilder().setMovie(movie).build());
                      });
        responseObserver.onCompleted();
    }
}
```

***UserPreferencesServiceImpl.java***

这个服务实现双向流场景：接收电影流，并回以筛选后的电影流。筛选是把传入的电影与用户偏好做匹配。它的方法签名里，StreamObserver 既是入参也是返回类型。

- StreamObserver<UserPreferencesRequest> —— 用于通过 `onNext()`、`onError()`、`onCompleted()` 接收来自客户端的消息流
- StreamObserver<UserPreferencesResponse> —— 用于通过 `onNext()`、`onError()`、`onCompleted()` 向客户端回以消息流

真实世界里匹配用户偏好的逻辑会很复杂，会涉及跟踪用户行为——看过、收藏、评分、喜欢、不喜欢等。这里我们把这些复杂度全部抛开，实现一个相当简单的 *isEligible()* 方法：用一个简单的随机计算决定某部电影是否入选。

```
public class UserPreferencesServiceImpl extends 
       UserPreferencesServiceGrpc.UserPreferencesServiceImplBase {
    @Override
    public StreamObserver<UserPreferencesRequest>
    getShortlistedMovies(StreamObserver<UserPreferencesResponse>        
      responseObserver) {
        StreamObserver<UserPreferencesRequest> streamObserver =
                new StreamObserver<UserPreferencesRequest>() {
            @Override
            public void onNext(UserPreferencesRequest value) {
                if (isEligible(value.getMovie())) {
                    responseObserver
                        .onNext(UserPreferencesResponse
                        .newBuilder()
                        .setMovie(value.getMovie()).build());
                }
            }
            @Override
            public void onError(Throwable t) {
                responseObserver.onError(Status.INTERNAL
                        .withDescription("Internal server error")
                        .asRuntimeException());
            }
            @Override
            public void onCompleted() {
                responseObserver.onCompleted();
            }
        };
        return streamObserver;
    }
    private boolean isEligible(Movie movie) {
        return (new SecureRandom().nextInt() % 4 != 0);
    }
}
```

***RecommenderServiceImpl.java***

这个服务实现 client streaming 用例。它接收 User Preferences 筛选出来的电影流，挑出一部作为推荐结果返回给客户端。方法签名与上一种情况类似，区别在于 responseObserver 的 `onNext()` 只被调用一次，向客户端发送单条消息。Recommender 随机挑一部电影作为输出。`getMovieForRecommendation()` 的实现如下。

```
public class RecommenderServiceImpl extends 
        RecommenderServiceGrpc.RecommenderServiceImplBase {
    @Override
    public StreamObserver<RecommenderRequest> 
    getRecommendedMovie(StreamObserver<RecommenderResponse>   
      responseObserver) {
        StreamObserver<RecommenderRequest> streamObserver = 
                new StreamObserver<RecommenderRequest>() {
            List<Movie> movies = new ArrayList<>();
            public void onNext(RecommenderRequest value) {
                movies.add(value.getMovie());
            }
            public void onError(Throwable t) {
                responseObserver.onError(Status.INTERNAL
                        .withDescription("Internal server error")
                        .asRuntimeException());
            }
            public void onCompleted() {
                if (movies.size() > 0) {
                    responseObserver
                      .onNext(RecommenderResponse.newBuilder()
                      .setMovie(findMovieForRecommendation(movies))
                      .build());
                    responseObserver.onCompleted();
                } else {
                    responseObserver
                      .onError(Status.NOT_FOUND
                      .withDescription("Sorry, found no movies to                     
                       recommend!").asRuntimeException());
                }
            }
        };
        return streamObserver;
    }
    private Movie findMovieForRecommendation(List<Movie> movies) {
        int random = new SecureRandom().nextInt(movies.size());
        return movies.stream().skip(random).findAny().get();
    }
}
```

***MovieControllerServiceImpl.java***

最后来实现 Movie Controller 的服务方法。它是关键服务，负责管理与另外三个服务的 gRPC 集成。

该服务做的事如下：

- 接收 genre 输入，从 MovieStore 服务拉取电影列表
- 把电影请求流发给 UserPreferences 服务，后者回以筛选后的电影消息流
- 把筛选后的电影消息发给 Recommender 服务，由它推荐其中一部
- 把 Recommender 服务返回的电影作为结果，响应 MovieFinderClient 的请求

为连接各个 gRPC server 建立了 channel，然后用这些 channel 装配 client stub，用来发起远程服务调用。请注意我们把 *usePlainText()* 配置上了，以关闭 TLS 校验。gRPC 默认期望已经配置好 TLS。生产环境应在 channel 配置里提供 TLS 设置。

CountDownLatch 用来确保主线程等待异步 stream observer 完成执行。

```
public class MovieControllerServiceImpl extends
      MovieControllerServiceGrpc.MovieControllerServiceImplBase {
    public static final int MOVIES_SERVICE_PORT = 50052;
    public static final int USER_PREFERENCES_SERVICE_PORT = 50053;
    public static final int RECOMMENDER_SERVICE_PORT = 50054;
    @Override
    public void getMovie(MovieRequest request,
                         StreamObserver<MovieResponse>  
                         responseObserver) {
        String userId = request.getUserid();
        MovieStoreServiceGrpc.MovieStoreServiceBlockingStub        
           movieStoreClient =
                MovieStoreServiceGrpc
                .newBlockingStub(getChannel(MOVIES_SERVICE_PORT));
        UserPreferencesServiceGrpc.UserPreferencesServiceStub        
          userPreferencesClient = UserPreferencesServiceGrpc
            .newStub(getChannel(USER_PREFERENCES_SERVICE_PORT));
        RecommenderServiceGrpc.RecommenderServiceStub      
          recommenderClient =
                RecommenderServiceGrpc
                .newStub(getChannel(RECOMMENDER_SERVICE_PORT));
        
        CountDownLatch latch = new CountDownLatch(1);
        StreamObserver<RecommenderRequest> 
          recommenderRequestObserver =
                recommenderClient
                .getRecommendedMovie(new  
                    StreamObserver<RecommenderResponse>() {
                      public void onNext(RecommenderResponse value) {
                        responseObserver.onNext(MovieResponse
                                .newBuilder()
                                .setMovie(value.getMovie()).build());
                        System.out.println("Recommended movie " +  
                        value.getMovie());
                      }
                      public void onError(Throwable t) {
                        responseObserver.onError(t);
                        latch.countDown();
                      }
                      public void onCompleted() {
                        responseObserver.onCompleted();
                        latch.countDown();
                      }
                  });
        StreamObserver<UserPreferencesRequest> 
          streamObserver =
                userPreferencesClient
                .getShortlistedMovies(new    
                   StreamObserver<UserPreferencesResponse>() {
                    public void onNext(UserPreferencesResponse value){       
                      recommenderRequestObserver
                      .onNext(RecommenderRequest.newBuilder()
                      .setUserid(userId)
                      .setMovie(value.getMovie()).build());
                    }
                    
                  public void onError(Throwable t) {
                    }
                    @Override
                    public void onCompleted() {
                        recommenderRequestObserver.onCompleted();
                    }
                });
        movieStoreClient.getMovies(MovieStoreRequest.newBuilder()
                .setGenre(request.getGenre()).build())
                .forEachRemaining(response -> {                     
                   streamObserver
                   .onNext(UserPreferencesRequest.newBuilder()
                   .setUserid(userId).setMovie(response.getMovie())
                   .build());
                });
        streamObserver.onCompleted();
        try {
            latch.await(3L, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            e.printStackTrace();
        }
    }
    private ManagedChannel getChannel(int port) {
        return ManagedChannelBuilder.forAddress("localhost", port)
                .usePlaintext()
                .build();
    }
}
```

四个服务之间的调用关系可以概括为一张扇出图：

{{< figure src="/images/posts/cncf/141-grpc-in-action-example-using-java-microservices/01-call-graph.svg" caption="MovieController 以一个 unary 入口接收请求，随后分别用 server streaming、双向流、client streaming 调下游三个服务，四种 gRPC API 类型在这个链路上各出现一次。" >}}

**微服务就绪——该复查了**

四个微服务的开发都完成了。继续之前，先停下来核对以下几点：

- 服务实现类在所有对应的 gRPC server 里都正确映射
- *MovieControllerServiceImpl* 中 gRPC client 定义引用的端口映射，与各自 server 的端口一致

**实现 Movie Finder 客户端**

现在开发调用 moviecontroller 服务的客户端。做法与 MovieControllerServiceImpl 里已经用过的类似。

```
public class MovieFinderClient {
    public static final int MOVIE_CONTROLLER_SERVICE_PORT = 50051;
    public static void main(String[] args) {
        ManagedChannel channel = ManagedChannelBuilder
                .forAddress("localhost",  
                   MOVIE_CONTROLLER_SERVICE_PORT)
                .usePlaintext()
                .build();
         MovieControllerServiceGrpc.MovieControllerServiceBlockingStub 
                 movieFinderClient = MovieControllerServiceGrpc
                 .newBlockingStub(channel);
        try {
            MovieResponse movieResponse = movieFinderClient
                    .getMovie(MovieRequest.newBuilder()
                    .setGenre(Genre.ACTION)
                    .setUserid("abc")
                    .build());
            System.out.println("Recommended movie " + 
                     movieResponse.getMovie());
        } catch (StatusRuntimeException e) {
            System.out.println("Recommended movie not found!");
            e.printStackTrace();
        }
    }
}
```

**测试应用**

好，这个示例所有类的开发都完成了。现在该测这套东西了。

先启动所有 gRPC server。最简单的做法是通过 IDE 运行这些应用。如果一切符合预期，你应该有四个 gRPC server 在运行并等待请求。然后运行 MovieFinderClient 应用。在这个示例里，我把 genre 输入设成了 ACTION 来获取推荐电影。

会依次执行下面这些步骤：

- MovieFinderClient 带着 genre 输入，对 MovieController 发起 `getMovie` rpc 调用
- MovieController 接收 genre 输入，从 MovieStore 服务拉取电影列表
- MovieController 把电影请求流发给 UserPreferences 服务，后者回以筛选后的电影消息流
- MovieController 把筛选后的电影消息发给 Recommender 服务，由它推荐其中一部
- MovieController 把 Recommender 服务返回的电影作为结果，响应 MovieFinderClient 的请求

生成的输出片段大致如下（原文此处未附示例输出）：

**结论**

gRPC 已成为微服务架构中 RESTful API 的一个非常流行的替代方案。gRPC 开箱即用地提供多项好处：底层利用 HTTP/2，在分布式系统中实现快速、高效、对网络友好的集成。它还通过契约优先（contract first）的做法、server / client 样板代码生成，以及对多语言微服务集成的支持，提升开发者生产力。借助 client / server 与双向流支持，gRPC 也让开发者有更多自由去设计灵活的 API 定义。

这个示例试图展示的，是在一个典型的 Java 微服务方案里能用 gRPC 达成的基本集成模式。

---

## 总结

- **四种 API 类型不是四个独立技术点，而是同一条链路上的不同环节**：入口 unary、拉数据 server streaming、筛选双向流、收敛结论 client streaming——按「数据量随时间变化的方向」选型即可。
- **契约先行是收益最大的一步**：`.proto` 定完，Gradle 的 `generateProto` 就给出 builder、stub 和 ImplBase，客户端与服务端的类型安全由代码生成保证，不再靠人工对齐 JSON 字段。
- **阻塞与异步要分清**：`newBlockingStub()` 只能用在 unary / server streaming 这种「请求发完等响应」的形状；client streaming 和双向流必须用 `newStub()` 配 `StreamObserver`。
- **流式调用容易踩的坑在生命周期**：`onCompleted()` 漏调会挂住对端，`onError()` 里不 `countDown()` 会让 `latch.await()` 白等满超时；示例用 3 秒超时兜底，生产环境应改成可配置并加上日志。
- **示例级配置不能上生产**：`usePlaintext()`、`localhost` 硬编码、随机数当推荐逻辑、手写死的电影列表，这四处都得换。
- 一句话：gRPC 的复杂度不在语法，而在你是否想清楚了「哪一段该流、哪一段该等」。

package hub;

import com.atomikos.spring.*;
import org.apache.activemq.ActiveMQXAConnectionFactory;
import org.apache.activemq.broker.BrokerService;
import org.postgresql.xa.PGXADataSource;
import org.springframework.context.annotation.*;
import org.springframework.core.env.Environment;
import org.springframework.jms.core.JmsTemplate;

@Configuration
class Resources {
  @Bean
  AtomikosDataSourceBean dataSource(Environment e) {
    var pg = new PGXADataSource();
    pg.setUrl(e.getRequiredProperty("DB_URL"));
    pg.setUser("learning");
    pg.setPassword(e.getRequiredProperty("DB_PASSWORD"));
    var source = new AtomikosDataSourceBean();
    source.setUniqueResourceName("learning");
    source.setXaDataSource(pg);
    source.setMaxPoolSize(16);
    source.setLocalTransactionMode(true);
    return source;
  }

  @Bean(initMethod = "start", destroyMethod = "stop")
  BrokerService broker(Environment env) {
    var b = new BrokerService();
    b.setBrokerName(env.getProperty("broker.name", "studyhub"));
    b.setUseJmx(false);
    b.setDataDirectory(env.getProperty("broker.directory", "state/broker"));
    b.setPersistent(true);
    b.setUseShutdownHook(false);
    return b;
  }

  @Bean
  AtomikosConnectionFactoryBean outbound(BrokerService broker) {
    var factory = new AtomikosConnectionFactoryBean();
    factory.setUniqueResourceName("study-broker");
    factory.setXaConnectionFactory(
        new ActiveMQXAConnectionFactory(broker.getVmConnectorURI() + "?create=false"));
    factory.setMaxPoolSize(8);
    return factory;
  }

  @Bean
  JmsTemplate publisher(AtomikosConnectionFactoryBean outbound) {
    return new JmsTemplate(outbound);
  }
}

from rest_framework import serializers
from .models import Organization, User, AgentInstance, DataSource, Article
import pandas as pd
import os

class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ['name', 'is_demo', 'data_source_connected']

class UserSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'role', 'organization_name']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        organization_name = validated_data.pop('organization_name')
        try:
            organization = Organization.objects.get(name=organization_name)
        except Organization.DoesNotExist:
            raise serializers.ValidationError(f"No Organization found with name {organization_name}")
        except Organization.MultipleObjectsReturned:
            raise serializers.ValidationError(f"Multiple Organizations found with name {organization_name}. Ensure organization names are unique.")
        user = User.objects.create(**validated_data, organization=organization)
        return user

class AgentInstanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentInstance
        fields = ['agent_id', 'organization', 'agent_instance_name', 'configuration', 'datasource', 'mapping_config']

class DataSourceSerializer(serializers.ModelSerializer):
    file = serializers.FileField()
    name = serializers.CharField(required=False, allow_blank=True)
    source_type = serializers.CharField(required=False, allow_blank=True)
    table_name = serializers.CharField(required=False, allow_blank=True)
    date_column = serializers.CharField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    connection_params = serializers.JSONField(required=False, default=dict)

    class Meta:
        model = DataSource
        fields = ['name', 'source_type', 'file', 'connection_params', 'table_name', 'date_column', 'description']

    def validate(self, data):
        # Ensure file is provided and is a CSV
        if 'file' not in data or not data['file'].name.endswith('.csv'):
            raise serializers.ValidationError("A valid CSV file is required")

        # Default values
        data['source_type'] = data.get('source_type', 'csv')
        data['name'] = data.get('name', os.path.splitext(data['file'].name)[0])
        data['table_name'] = data.get('table_name', data['name'])
        data['description'] = data.get('description', f"Data source for {data['name']}")
        data['connection_params'] = data.get('connection_params', {"delimiter": ",", "encoding": "utf-8"})

        # Read CSV to determine columns
        try:
            df = pd.read_csv(
                data['file'],
                delimiter=data['connection_params'].get('delimiter', ','),
                encoding=data['connection_params'].get('encoding', 'utf-8')
            )
            if df.empty:
                raise serializers.ValidationError("CSV file is empty")

            csv_columns = df.columns.tolist()
            # Dynamically set date_column
            if not data.get('date_column'):
                date_cols = [col for col in csv_columns if 'date' in col.lower()]
                data['date_column'] = date_cols[0] if date_cols else csv_columns[0] if csv_columns else ''
        except Exception as e:
            raise serializers.ValidationError(f"Error reading CSV: {str(e)}")

        return data

class DataSourceLinkSerializer(serializers.Serializer):
    datasource_id = serializers.UUIDField()
    mapping_config = serializers.DictField(required=False, allow_null=True)

    def validate(self, data):
        datasource_id = data.get('datasource_id')
        try:
            datasource = DataSource.objects.get(id=datasource_id)
        except DataSource.DoesNotExist:
            raise serializers.ValidationError(f"No DataSource found with id {datasource_id}")

        if datasource.source_type != 'csv' or not datasource.file:
            raise serializers.ValidationError("DataSource must be a CSV with a valid file")

        try:
            df = pd.read_csv(
                datasource.file.path,
                delimiter=datasource.connection_params.get('delimiter', ','),
                encoding=datasource.connection_params.get('encoding', 'utf-8')
            )
            if df.empty:
                raise serializers.ValidationError("CSV file is empty")

            csv_columns = df.columns.tolist()
            mapping_config = data.get('mapping_config')

            if mapping_config:
                date_column = mapping_config.get('date_column')
                metric_columns = mapping_config.get('metric_columns', [])
                category_columns = mapping_config.get('category_columns', [])
                if date_column and date_column not in csv_columns:
                    raise serializers.ValidationError(f"Date column '{date_column}' not found in CSV")
                for col in metric_columns + category_columns:
                    if col not in csv_columns:
                        raise serializers.ValidationError(f"Column '{col}' not found in CSV")
            else:
                data['mapping_config'] = {
                    'date_column': datasource.date_column,
                    'metric_columns': [col for col in csv_columns if df[col].dtype in ['int64', 'float64']],
                    'category_columns': [col for col in csv_columns if df[col].dtype == 'object' and col != datasource.date_column]
                }
        except Exception as e:
            raise serializers.ValidationError(f"Error reading CSV: {str(e)}")
        return data

class ArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = ['id', 'title', 'content', 'agent_instance', 'created_at']

class ArticleCreateSerializer(serializers.Serializer):
    agent_instance_id = serializers.IntegerField()
    articles = serializers.ListField(
        child=serializers.DictField(),
        allow_empty=True
    )

    def validate(self, data):
        agent_instance_id = data.get('agent_instance_id')
        try:
            AgentInstance.objects.get(id=agent_instance_id)
        except AgentInstance.DoesNotExist:
            raise serializers.ValidationError(f"No AgentInstance found with id {agent_instance_id}")

        articles = data.get('articles', [])
        for article in articles:
            if 'title' not in article or 'content' not in article:
                raise serializers.ValidationError("Each article must have 'title' and 'content' fields")
        return data